"""
Generate structured format outputs (JSON, YAML) from RDF schema model.
"""
import json
import logging
from pathlib import Path
from typing import Dict, List, Any

import yaml

try:
    from ..rdf_schema_model import (
        OntologySchema,
        ClassSchema,
        PropertySchema,
        Relationship,
        PropertyType,
    )
except ImportError:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from rdf_schema_model import (
        OntologySchema,
        ClassSchema,
        PropertySchema,
        Relationship,
        PropertyType,
    )

logger = logging.getLogger(__name__)


def generate_json_schema(ontology: OntologySchema, output_path: Path) -> None:
    """
    Generate JSON schema definition from ontology.
    
    Args:
        ontology: OntologySchema object to export
        output_path: Path to output JSON file
    """
    logger.info(f"Generating JSON schema: {output_path}")
    
    schema_dict = _ontology_to_dict(ontology)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(schema_dict, f, indent=2, ensure_ascii=False)
    
    logger.info(f"JSON schema written to: {output_path}")


def generate_yaml_schema(ontology: OntologySchema, output_path: Path) -> None:
    """
    Generate YAML schema definition from ontology.
    
    Args:
        ontology: OntologySchema object to export
        output_path: Path to output YAML file
    """
    logger.info(f"Generating YAML schema: {output_path}")
    
    schema_dict = _ontology_to_dict(ontology)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        yaml.dump(schema_dict, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
    
    logger.info(f"YAML schema written to: {output_path}")


def _ontology_to_dict(ontology: OntologySchema) -> Dict[str, Any]:
    """Convert ontology schema to dictionary."""
    classes = []
    for class_name in sorted(ontology.classes.keys()):
        class_schema = ontology.classes[class_name]
        classes.append(_class_to_dict(class_schema))
    
    properties = []
    for prop_name in sorted(ontology.properties.keys()):
        prop_schema = ontology.properties[prop_name]
        properties.append(_property_to_dict(prop_schema))
    
    relationships = []
    for rel in ontology.get_all_relationships():
        relationships.append(_relationship_to_dict(rel))
    
    stats = ontology.get_statistics()
    
    schema_dict = {
        "ontology": {
            "name": ontology.name,
            "uri": ontology.uri,
            "statistics": stats
        },
        "classes": classes,
        "properties": properties,
        "relationships": relationships
    }
    
    return schema_dict


def _class_to_dict(class_schema: ClassSchema) -> Dict[str, Any]:
    """Convert class schema to dictionary."""
    properties = []
    for prop in sorted(class_schema.properties, key=lambda p: p.name):
        properties.append(_property_to_dict(prop))
    
    return {
        "name": class_schema.name,
        "uri": class_schema.uri,
        "description": class_schema.description,
        "superclasses": class_schema.superclasses,
        "subclasses": class_schema.subclasses,
        "properties": properties
    }


def _property_to_dict(prop_schema: PropertySchema) -> Dict[str, Any]:
    """Convert property schema to dictionary."""
    return {
        "name": prop_schema.name,
        "uri": prop_schema.uri,
        "type": prop_schema.property_type.value,
        "range": prop_schema.range,
        "domains": prop_schema.domains,
        "description": prop_schema.description,
        "max_cardinality": prop_schema.max_cardinality,
        "min_cardinality": prop_schema.min_cardinality
    }


def _relationship_to_dict(rel: Relationship) -> Dict[str, Any]:
    """Convert relationship to dictionary."""
    return {
        "from_class": rel.from_class,
        "to_class": rel.to_class,
        "type": rel.relationship_type,
        "property_name": rel.property_name,
        "description": rel.description
    }

