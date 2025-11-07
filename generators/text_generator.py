"""
Generate Markdown documentation from RDF schema model.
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


def generate_text_documentation(ontology: OntologySchema, output_path: Path, custom_name: Optional[str] = None) -> None:
    """
    Generate Markdown documentation from ontology schema.
    
    Args:
        ontology: OntologySchema object to document
        output_path: Path to output Markdown file
    """
    logger.info(f"Generating text documentation: {output_path}")
    
    lines = []
    
    # Title
    ontology_name = custom_name or ontology.name or "RDF Ontology"
    lines.append(f"# {ontology_name} Schema Documentation\n")
    lines.append(f"*Generated ontology documentation*\n")
    
    if ontology.uri:
        lines.append(f"**Ontology URI:** `{ontology.uri}`\n")
    
    # Overview
    stats = ontology.get_statistics()
    lines.append("## Overview\n")
    lines.append(f"This ontology contains **{stats['class_count']}** classes with **{stats['property_count']}** properties.")
    lines.append(f"- **{stats['object_property_count']}** object properties")
    lines.append(f"- **{stats['datatype_property_count']}** datatype properties")
    if stats['relationship_count'] > 0:
        lines.append(f"- **{stats['relationship_count']}** relationships between classes.\n")
    else:
        lines.append("\n")
    
    # Table of Contents
    lines.append("## Table of Contents\n")
    lines.append("- [Overview](#overview)")
    if ontology.namespaces:
        lines.append("- [Namespaces](#namespaces)")
    lines.append("- [Index](#index)")
    lines.append("- [Relationships](#relationships)")
    lines.append("- [Classes](#classes)")
    for class_name in sorted(ontology.classes.keys()):
        anchor = class_name.lower().replace(' ', '-').replace('_', '-').replace(':', '-')
        lines.append(f"  - [{class_name}](#{anchor})")
    lines.append("")
    
    # Namespaces Section
    if ontology.namespaces:
        lines.append("## Namespaces\n")
        lines.append("The following namespace prefixes are used in this ontology:\n")
        lines.append("| Prefix | URI |")
        lines.append("|--------|-----|")
        for prefix in sorted(ontology.namespaces.keys()):
            uri = ontology.namespaces[prefix]
            lines.append(f"| `{prefix}` | `{uri}` |")
        lines.append("")
    
    # Index Section
    lines.append("## Index\n")
    lines.append("### Classes\n")
    for class_name in sorted(ontology.classes.keys()):
        class_schema = ontology.classes[class_name]
        prop_count = len(class_schema.properties)
        desc = f" - {class_schema.description}" if class_schema.description else ""
        lines.append(f"- **{class_name}** ({prop_count} properties){desc}")
    lines.append("")
    
    # Relationships Section
    all_relationships = ontology.get_all_relationships()
    if all_relationships:
        lines.append("## Relationships\n")
        lines.append("The following relationships exist between classes:\n")
        lines.append("| From Class | To Class | Type | Property |")
        lines.append("|------------|----------|------|----------|")
        
        for rel in all_relationships:
            prop_str = rel.property_name or "-"
            lines.append(
                f"| {rel.from_class} | {rel.to_class} | {rel.relationship_type} | {prop_str} |"
            )
        lines.append("")
    
    # Classes Section (moved to end)
    lines.append("## Classes\n")
    
    for class_name in sorted(ontology.classes.keys()):
        class_schema = ontology.classes[class_name]
        lines.extend(_generate_class_section(class_schema, ontology))
    
    # Write to file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    logger.info(f"Text documentation written to: {output_path}")


def _generate_class_section(class_schema: ClassSchema, ontology: OntologySchema) -> list:
    """Generate documentation section for a single OWL class."""
    lines = []
    
    # Class header (anchor is auto-generated from heading in most Markdown processors)
    lines.append(f"### {class_schema.name}\n")
    
    # Class description
    if class_schema.description:
        lines.append(f"{class_schema.description}\n")
    
    # Class metadata
    lines.append(f"**Properties:** {len(class_schema.properties)}")
    if class_schema.uri:
        lines.append(f" | **URI:** `{class_schema.uri}`")
    lines.append("\n")
    
    # Superclasses
    if class_schema.superclasses:
        lines.append("**Extends:** ")
        lines.append(", ".join([f"`{sc}`" for sc in class_schema.superclasses]))
        lines.append("\n")
    
    # Subclasses
    if class_schema.subclasses:
        lines.append("**Extended by:** ")
        lines.append(", ".join([f"`{sc}`" for sc in class_schema.subclasses]))
        lines.append("\n")
    
    # Properties table
    if class_schema.properties:
        lines.append("| Property Name | Type | Domain | Range | Description |")
        lines.append("|---------------|------|--------|-------|-------------|")
        
        for prop in sorted(class_schema.properties, key=lambda p: p.name):
            type_str = prop.property_type.value
            desc_str = prop.description or ""
            # Escape pipe characters in description
            desc_str = desc_str.replace('|', '\\|')
            
            # Format domain(s) - show all domains if property has multiple
            domain_str = ", ".join(prop.domains) if prop.domains else "-"
            
            # Add cardinality if available
            range_str = prop.range
            if prop.min_cardinality is not None or prop.max_cardinality is not None:
                min_str = str(prop.min_cardinality) if prop.min_cardinality is not None else "0"
                max_str = str(prop.max_cardinality) if prop.max_cardinality is not None else "*"
                range_str += f" [{min_str}..{max_str}]"
            
            lines.append(f"| {prop.name} | {type_str} | {domain_str} | {range_str} | {desc_str} |")
        
        lines.append("")
    else:
        lines.append("*No properties defined for this class.*\n")
    
    return lines

