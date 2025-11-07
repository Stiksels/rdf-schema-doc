"""
Command-line interface for RDF schema documentation tool.
"""
import click
from pathlib import Path
from typing import List, Optional

try:
    from .config import Config
except ImportError:
    from config import Config


@click.command()
@click.option(
    '--input', '-i',
    required=True,
    type=click.Path(exists=True, path_type=Path),
    help='Path to input RDF/OWL file'
)
@click.option(
    '--input-format', '-f',
    type=click.Choice(['turtle', 'xml', 'json-ld', 'nt'], case_sensitive=False),
    default=None,
    help='Input file format (turtle, xml, json-ld, nt). Auto-detected if not specified.'
)
@click.option(
    '--output-dir', '-o',
    type=click.Path(path_type=Path),
    default=Path('./schema-docs'),
    help='Output directory for generated documentation (default: ./schema-docs)'
)
@click.option(
    '--formats',
    multiple=True,
    type=click.Choice(['text', 'uml', 'json', 'yaml'], case_sensitive=False),
    default=['text', 'uml', 'json', 'yaml'],
    help='Output formats to generate (can specify multiple times). Default: text, uml, json, yaml'
)
@click.option(
    '--ontology-name',
    type=str,
    default=None,
    help='Custom name for the ontology (overrides extracted name from URI)'
)
def main(input: Path, input_format: Optional[str], output_dir: Path, formats: tuple, ontology_name: Optional[str]) -> None:
    """
    Generate RDF OWL ontology documentation from RDF files.
    
    This tool processes OWL ontology files and generates
    comprehensive documentation in multiple formats suitable for
    semantic mapping workshops and ontology visualization.
    """
    # Convert formats tuple to list
    formats_list = list(formats) if formats else ['text', 'uml', 'json', 'yaml']
    
    # Create config
    config = Config(
        input_path=input,
        input_format=input_format,
        output_dir=output_dir,
        output_formats=formats_list,
        ontology_name=ontology_name
    )
    
    # Import here to avoid circular imports
    try:
        from .main import process_rdf_file
    except ImportError:
        from main import process_rdf_file
    
    try:
        process_rdf_file(config)
        click.echo(f"✓ Documentation generated successfully in {output_dir}")
    except Exception as e:
        click.echo(f"✗ Error: {e}", err=True)
        raise click.Abort()


if __name__ == '__main__':
    main()

