"""
Generate UML diagrams from RDF schema model (PlantUML and Mermaid formats).
"""
import logging
from pathlib import Path
from typing import Optional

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


def _sanitize_mermaid_name(name: str) -> str:
    """
    Sanitize a name for Mermaid ER diagrams.
    
    Mermaid doesn't support colons, dots, and other special characters in names,
    so we replace them with underscores.
    
    Args:
        name: Original name (may contain colons, dots, e.g., "adms:Identifier", "cp:Activiteit.beschikbaarheid")
    
    Returns:
        Sanitized name safe for Mermaid (e.g., "adms_Identifier", "cp_Activiteit_beschikbaarheid")
    """
    # Replace colons with underscores for Mermaid compatibility
    sanitized = name.replace(':', '_')
    # Replace dots with underscores (e.g., "Activiteit.beschikbaarheid" -> "Activiteit_beschikbaarheid")
    sanitized = sanitized.replace('.', '_')
    # Also replace other problematic characters
    sanitized = sanitized.replace(' ', '_')
    sanitized = sanitized.replace('-', '_')
    return sanitized


def generate_plantuml_diagram(ontology: OntologySchema, output_path: Path) -> None:
    """
    Generate PlantUML class diagram from ontology schema.
    
    Args:
        ontology: OntologySchema object to diagram
        output_path: Path to output PlantUML file
    """
    logger.info(f"Generating PlantUML diagram: {output_path}")
    
    lines = []
    
    # Header
    ontology_name = ontology.name or "RDF Ontology"
    lines.append("@startuml")
    lines.append(f"title {ontology_name} Schema Diagram")
    lines.append("")
    
    # Generate class for each OWL class
    for class_name in sorted(ontology.classes.keys()):
        class_schema = ontology.classes[class_name]
        lines.extend(_generate_plantuml_class(class_schema))
        lines.append("")
    
    # Generate relationships
    all_relationships = ontology.get_all_relationships()
    if all_relationships:
        lines.append("' Relationships")
        for rel in all_relationships:
            if rel.relationship_type == "subclass":
                lines.append(f"{rel.to_class} <|-- {rel.from_class} : subclass")
            elif rel.relationship_type == "object_property":
                prop_name = rel.property_name or "property"
                lines.append(f"{rel.from_class} --> {rel.to_class} : {prop_name}")
        lines.append("")
    
    lines.append("@enduml")
    
    # Write to file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    logger.info(f"PlantUML diagram written to: {output_path}")


def generate_mermaid_diagram(ontology: OntologySchema, output_path: Path) -> None:
    """
    Generate Mermaid ER diagram from ontology schema.
    
    Args:
        ontology: OntologySchema object to diagram
        output_path: Path to output Mermaid file
    """
    logger.info(f"Generating Mermaid diagram: {output_path}")
    
    lines = []
    
    # Header
    ontology_name = ontology.name or "RDF Ontology"
    lines.append("erDiagram")
    lines.append("")
    
    # Generate entity for each OWL class
    for class_name in sorted(ontology.classes.keys()):
        class_schema = ontology.classes[class_name]
        lines.extend(_generate_mermaid_entity(class_schema))
        lines.append("")
    
    # Generate relationships
    # Create a mapping from original names to sanitized names for relationships
    name_mapping = {}
    for class_name in ontology.classes.keys():
        name_mapping[class_name] = _sanitize_mermaid_name(class_name)
    
    all_relationships = ontology.get_all_relationships()
    if all_relationships:
        lines.append("    %% Relationships")
        for rel in all_relationships:
            from_class_sanitized = name_mapping.get(rel.from_class, _sanitize_mermaid_name(rel.from_class))
            to_class_sanitized = name_mapping.get(rel.to_class, _sanitize_mermaid_name(rel.to_class))
            
            if rel.relationship_type == "subclass":
                # Mermaid subclass: parent ||--o{ child
                lines.append(f'    {to_class_sanitized} ||--o{{ {from_class_sanitized} : "subclass"')
            elif rel.relationship_type == "object_property":
                # Mermaid property relationship: domain ||--o{ range
                prop_name = rel.property_name or "property"
                prop_name_sanitized = _sanitize_mermaid_name(prop_name)
                lines.append(f'    {from_class_sanitized} ||--o{{ {to_class_sanitized} : "{prop_name_sanitized}"')
        lines.append("")
    
    # Write to file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    logger.info(f"Mermaid diagram written to: {output_path}")


def _generate_plantuml_class(class_schema: ClassSchema) -> list:
    """Generate PlantUML class definition for an OWL class."""
    lines = []
    
    lines.append(f"class {class_schema.name} {{")
    
    # Add description as note
    if class_schema.description:
        # Escape special characters for PlantUML
        desc = class_schema.description.replace('"', '\\"')
        lines.append(f"  note top : {desc}")
        lines.append("")
    
    # Superclasses
    if class_schema.superclasses:
        for superclass in class_schema.superclasses:
            lines.append(f"  ** extends {superclass} **")
        lines.append("")
    
    # Properties
    for prop in sorted(class_schema.properties, key=lambda p: p.name):
        # Format: +name: type (range)
        visibility = "+"  # Public in UML
        
        if prop.property_type == PropertyType.OBJECT_PROPERTY:
            prop_line = f"  {visibility}{prop.name}: {prop.range}"
        else:
            prop_line = f"  {visibility}{prop.name}: {prop.range}"
        
        # Add cardinality if available
        if prop.min_cardinality is not None or prop.max_cardinality is not None:
            min_str = str(prop.min_cardinality) if prop.min_cardinality is not None else "0"
            max_str = str(prop.max_cardinality) if prop.max_cardinality is not None else "*"
            prop_line += f" [{min_str}..{max_str}]"
        
        lines.append(prop_line)
    
    lines.append("}")
    
    return lines


def _generate_mermaid_entity(class_schema: ClassSchema) -> list:
    """Generate Mermaid entity definition for an OWL class."""
    lines = []
    
    # Mermaid entity syntax:
    # EntityName {
    #   type field_name
    # }
    
    # Sanitize entity name (remove colons)
    entity_name = _sanitize_mermaid_name(class_schema.name)
    lines.append(f"    {entity_name} {{")
    
    # Add properties as attributes
    for prop in sorted(class_schema.properties, key=lambda p: p.name):
        # Format: type field_name
        # For object properties, show range class
        # For datatype properties, show XSD datatype
        # Sanitize both range and property name
        range_sanitized = _sanitize_mermaid_name(prop.range)
        prop_name_sanitized = _sanitize_mermaid_name(prop.name)
        
        if prop.property_type == PropertyType.OBJECT_PROPERTY:
            # Object property: show range class
            field_line = f" {range_sanitized} {prop_name_sanitized}"
        else:
            # Datatype property: show datatype (already sanitized)
            field_line = f" {range_sanitized} {prop_name_sanitized}"
        
        lines.append(field_line)
    
    # If no properties, add a placeholder to make valid Mermaid
    if not class_schema.properties:
        lines.append(" STRING id")
    
    lines.append("    }")
    
    return lines

