import click
import sys
import os
from rich.console import Console
from rich.panel import Panel
from fluid.core import FluidEngine

console = Console()

@click.command()
@click.argument('source', type=str)
@click.argument('target', type=str)
@click.option('--from', '-f', 'source_format', help='Source format (e.g., json, yaml, csv)')
@click.option('--to', '-t', 'target_format', help='Target format (e.g., json, yaml, csv)')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
def main(source, target, source_format, target_format, verbose):
    """
    Fluid Format Shifter - Shift between any data format with record speed and accuracy.
    """
    engine = FluidEngine()
    
    import tempfile
    source_is_std = source == '-'
    target_is_std = target == '-'
    
    tmp_source = None
    tmp_target = None
    
    try:
        # Handle stdin
        if source_is_std:
            if not source_format:
                raise click.UsageError("Source format (--from) must be specified when using stdin")
            tmp_source = tempfile.NamedTemporaryFile(delete=False)
            tmp_source.write(sys.stdin.buffer.read())
            tmp_source.close()
            source_path = tmp_source.name
        else:
            source_path = source
            if not os.path.exists(source_path):
                raise click.UsageError(f"Source file {source_path} does not exist")

        # Handle stdout
        if target_is_std:
            if not target_format:
                raise click.UsageError("Target format (--to) must be specified when using stdout")
            tmp_target = tempfile.NamedTemporaryFile(delete=False)
            target_path = tmp_target.name
        else:
            target_path = target

        if verbose:
            console.print(f"[bold blue]Source:[/bold blue] {source} ({source_format or 'auto'})")
            console.print(f"[bold blue]Target:[/bold blue] {target} ({target_format or 'auto'})")
        
        engine.convert(source_path, target_path, source_format, target_format)
        
        # If target was stdout, read temp file and write to real stdout
        if target_is_std:
            with open(target_path, 'rb') as f:
                sys.stdout.buffer.write(f.read())
        else:
            console.print(Panel(
                f"[bold green]Success![/bold green] Converted [cyan]{source}[/cyan] to [cyan]{target}[/cyan]",
                title="Fluid Shifter",
                border_style="green"
            ))
            
    except Exception as e:
        error_console = Console(stderr=True)
        error_console.print(f"[bold red]Error:[/bold red] {str(e)}")
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)
    finally:
        if tmp_source:
            os.unlink(tmp_source.name)
        if tmp_target:
            os.unlink(tmp_target.name)

if __name__ == '__main__':
    main()
