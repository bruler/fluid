import os
import sys
import io
import json
import subprocess
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Type, List

# --- Core Utilities ---

def flatten_data(data: Any) -> Any:
    """Flattens nested dictionaries for tabular formats."""
    if isinstance(data, list):
        return [flatten_data(i) for i in data]
    if isinstance(data, dict):
        flat = {}
        def _flatten(d, prefix=''):
            for k, v in d.items():
                key = f"{prefix}{k}"
                if isinstance(v, dict):
                    _flatten(v, f"{key}_")
                elif isinstance(v, list):
                    flat[key] = json.dumps(v)
                else:
                    flat[key] = v
        _flatten(data)
        return flat
    return data

class FormatHandler(ABC):
    @abstractmethod
    def convert(self, source_path: str, target_path: str) -> None:
        pass

# --- Data Handlers ---

class DataHandler(FormatHandler):
    """Bridge for the previous data-centric logic"""
    def __init__(self, reader_type: str, writer_type: str):
        self.reader_type = reader_type
        self.writer_type = writer_type

    def _get_reader(self):
        if self.reader_type == 'json': return JSONHandler()
        if self.reader_type in ('yaml', 'yml'): return YAMLHandler()
        if self.reader_type == 'toml': return TOMLHandler()
        if self.reader_type == 'msgpack': return MsgpackHandler()
        if self.reader_type in ('csv', 'parquet', 'xlsx'): return TabularHandler(self.reader_type)
        if self.reader_type == 'ini': return INIHandler()
        raise ValueError(f"No reader for {self.reader_type}")

    def _get_writer(self):
        if self.writer_type == 'json': return JSONHandler()
        if self.writer_type in ('yaml', 'yml'): return YAMLHandler()
        if self.writer_type == 'toml': return TOMLHandler()
        if self.writer_type == 'msgpack': return MsgpackHandler()
        if self.writer_type in ('csv', 'parquet', 'xlsx'): return TabularHandler(self.writer_type)
        if self.writer_type == 'ini': return INIHandler()
        raise ValueError(f"No writer for {self.writer_type}")

    def convert(self, source_path: str, target_path: str) -> None:
        reader = self._get_reader()
        writer = self._get_writer()
        data = reader.read(source_path)
        writer.write(data, target_path)

# (Previous specialized handlers moved into helper classes)
class JSONHandler:
    def read(self, path):
        import orjson
        with open(path, 'rb') as f: return orjson.loads(f.read())
    def write(self, data, path):
        import orjson
        with open(path, 'wb') as f: f.write(orjson.dumps(data, option=orjson.OPT_INDENT_2))

class YAMLHandler:
    def read(self, path):
        import yaml
        try: from yaml import CLoader as Loader
        except ImportError: from yaml import Loader
        with open(path, 'r') as f: return yaml.load(f, Loader=Loader)
    def write(self, data, path):
        import yaml
        try: from yaml import CDumper as Dumper
        except ImportError: from yaml import Dumper
        with open(path, 'w') as f: yaml.dump(data, f, Dumper=Dumper, default_flow_style=False)

class TOMLHandler:
    def read(self, path):
        import toml
        return toml.load(path)
    def write(self, data, path):
        import toml
        if isinstance(data, list): data = {"items": data}
        with open(path, 'w') as f: toml.dump(data, f)

class MsgpackHandler:
    def read(self, path):
        import msgpack
        with open(path, 'rb') as f: return msgpack.unpack(f)
    def write(self, data, path):
        import msgpack
        with open(path, 'wb') as f: f.write(msgpack.packb(data))

class TabularHandler:
    def __init__(self, fmt): self.fmt = fmt
    def read(self, path):
        import polars as pl
        if self.fmt == 'csv': return pl.read_csv(path).to_dicts()
        if self.fmt == 'parquet': return pl.read_parquet(path).to_dicts()
        if self.fmt == 'xlsx':
            import pandas as pd
            return pd.read_excel(path).to_dict(orient='records')
    def write(self, data, path):
        import polars as pl
        flat = flatten_data(data)
        df = pl.DataFrame(flat) if isinstance(flat, list) else pl.DataFrame([flat])
        if self.fmt == 'csv': df.write_csv(path)
        elif self.fmt == 'parquet': df.write_parquet(path)
        elif self.fmt == 'xlsx': df.to_pandas().to_excel(path, index=False)

class INIHandler:
    def read(self, path):
        import configparser
        c = configparser.ConfigParser()
        c.read(path)
        return {s: dict(c.items(s)) for s in c.sections()}
    def write(self, data, path):
        import configparser
        c = configparser.ConfigParser()
        if isinstance(data, dict):
            for s, v in data.items():
                if isinstance(v, dict): c[s] = {ik: str(iv) for ik, iv in v.items()}
                else: 
                    if 'DEFAULT' not in c: c['DEFAULT'] = {}
                    c['DEFAULT'][s] = str(v)
        with open(path, 'w') as f: c.write(f)

# --- Media Handler (FFmpeg) ---

class MediaHandler(FormatHandler):
    def convert(self, source_path: str, target_path: str) -> None:
        # We use ffmpeg-python or direct subprocess for max control
        try:
            cmd = ['ffmpeg', '-y', '-i', source_path, target_path]
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"FFmpeg failed: {e.stderr.decode()}")

# --- Image Handler (Pillow) ---

class ImageHandler(FormatHandler):
    def convert(self, source_path: str, target_path: str) -> None:
        from PIL import Image
        with Image.open(source_path) as img:
            # Handle RGBA to RGB for JPEG if needed
            if target_path.lower().endswith(('.jpg', '.jpeg')) and img.mode == 'RGBA':
                img = img.convert('RGB')
            img.save(target_path)

# --- Engine ---

class FluidEngine:
    DATA_FORMATS = {'json', 'yaml', 'yml', 'toml', 'csv', 'parquet', 'xlsx', 'ini', 'msgpack'}
    IMAGE_FORMATS = {'png', 'jpg', 'jpeg', 'webp', 'gif', 'tiff', 'bmp', 'ico', 'heic'}
    MEDIA_FORMATS = {'mp4', 'mp3', 'aac', 'm4a', 'wav', 'flac', 'mkv', 'avi', 'mov', 'wmv', 'flv', 'ogg', 'webm'}

    def detect_type(self, format_name: str) -> str:
        fmt = format_name.lower()
        if fmt in self.DATA_FORMATS: return 'data'
        if fmt in self.IMAGE_FORMATS: return 'image'
        if fmt in self.MEDIA_FORMATS: return 'media'
        # Default to media for unknown extensions, ffmpeg is very robust
        return 'media'

    def detect_format(self, file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        if ext: return ext
        
        # Sniffing
        try:
            with open(file_path, 'rb') as f:
                head = f.read(2048)
                if head.startswith(b'{') or head.startswith(b'['): return 'json'
                if head.startswith(b'PK\x03\x04'): return 'xlsx'
                if head.startswith(b'PAR1'): return 'parquet'
                if head.startswith(b'\xff\xd8\xff'): return 'jpg'
                if head.startswith(b'\x89PNG\r\n\x1a\n'): return 'png'
                if head.startswith(b'RIFF') and head[8:12] == b'WAVE': return 'wav'
                if head.startswith(b'ID3') or head.startswith(b'\xff\xfb'): return 'mp3'
                if b'ftyp' in head: return 'mp4'
        except: pass
        return 'binary'

    def convert(self, source: str, target: str, src_fmt: str = None, tgt_fmt: str = None):
        if not src_fmt: src_fmt = self.detect_format(source)
        if not tgt_fmt: tgt_fmt = self.detect_format(target)

        src_type = self.detect_type(src_fmt)
        tgt_type = self.detect_type(tgt_fmt)

        # Cross-category conversions are tricky, but data->data or media->media is easy
        if src_type == 'data' and tgt_type == 'data':
            handler = DataHandler(src_fmt, tgt_fmt)
        elif src_type == 'image' and tgt_type == 'image':
            handler = ImageHandler()
        elif src_type == 'media' or tgt_type == 'media':
            # Even if image->video or video->image, ffmpeg can often handle it
            handler = MediaHandler()
        else:
            # Fallback to MediaHandler (FFmpeg) as it is the most universal
            handler = MediaHandler()

        handler.convert(source, target)
