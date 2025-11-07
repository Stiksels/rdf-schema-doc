"""
Main entry point for RDF schema documentation tool.
"""
import logging
from pathlib import Path

try:
    from .config import Config
    from .extract_rdf_schema import parse_rdf_ontology
    from .generators.text_generator import generate_text_documentation
    from .generators.rdf_uml_generator import generate_plantuml_diagram, generate_mermaid_diagram
    from .generators.structured_generator import (
        generate_json_schema,
        generate_yaml_schema,
    )
except ImportError:
    from config import Config
    from extract_rdf_schema import parse_rdf_ontology
    from generators.text_generator import generate_text_documentation
    from generators.rdf_uml_generator import generate_plantuml_diagram, generate_mermaid_diagram
    from generators.structured_generator import (
        generate_json_schema,
        generate_yaml_schema,
    )

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def process_rdf_file(config: Config) -> None:
    """
    Process RDF OWL file and generate documentation.
    
    Args:
        config: Configuration object with input/output paths and formats
    """
    logger.info("Starting RDF schema documentation generation")
    logger.info(f"Input: {config.input_path}")
    logger.info(f"Output directory: {config.output_dir}")
    logger.info(f"Output formats: {', '.join(config.output_formats)}")
    
    # Check input file exists
    if not config.input_path.exists():
        raise ValueError(f"Input file does not exist: {config.input_path}")
    
    if not config.input_path.is_file():
        raise ValueError(f"Input path is not a file: {config.input_path}")
    
    # Parse RDF ontology
    logger.info("Parsing RDF ontology...")
    ontology = parse_rdf_ontology(config.input_path, config.input_format)
    
    stats = ontology.get_statistics()
    logger.info(f"Ontology parsed: {stats['class_count']} classes, "
                f"{stats['property_count']} properties, {stats['relationship_count']} relationships")
    
    # Generate outputs
    if 'text' in config.output_formats:
        output_path = config.output_dir / 'schema_documentation.md'
        generate_text_documentation(ontology, output_path, custom_name=config.ontology_name)
    
    if 'uml' in config.output_formats:
        puml_path = config.output_dir / 'schema_diagram.puml'
        generate_plantuml_diagram(ontology, puml_path)
        
        mermaid_path = config.output_dir / 'schema_diagram.mmd'
        generate_mermaid_diagram(ontology, mermaid_path)
    
    if 'json' in config.output_formats:
        output_path = config.output_dir / 'schema.json'
        generate_json_schema(ontology, output_path)
    
    if 'yaml' in config.output_formats:
        output_path = config.output_dir / 'schema.yaml'
        generate_yaml_schema(ontology, output_path)
    
    logger.info("Documentation generation complete")


if __name__ == '__main__':
    # If run directly, use CLI
    try:
        from .cli import main as cli_main
    except ImportError:
        from cli import main as cli_main
    cli_main()

