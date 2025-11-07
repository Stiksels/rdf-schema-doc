"""
Extract schema information from RDF OWL ontology files.
"""
import logging
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from rdflib import Graph, URIRef, Namespace, RDF, RDFS, OWL, XSD
from rdflib.namespace import NamespaceManager

try:
    from .rdf_schema_model import (
        OntologySchema,
        ClassSchema,
        PropertySchema,
        Relationship,
        PropertyType,
    )
except ImportError:
    from rdf_schema_model import (
        OntologySchema,
        ClassSchema,
        PropertySchema,
        Relationship,
        PropertyType,
    )

logger = logging.getLogger(__name__)

# Standard namespaces
OWL_NS = Namespace("http://www.w3.org/2002/07/owl#")
RDFS_NS = Namespace("http://www.w3.org/2000/01/rdf-schema#")
RDF_NS = Namespace("http://www.w3.org/1999/02/22-rdf-syntax-ns#")
XSD_NS = Namespace("http://www.w3.org/2001/XMLSchema#")


def extract_short_name(uri: str, graph: Graph) -> str:
    """
    Extract a short name from a URI using namespace prefixes.
    
    Args:
        uri: Full URI string
        graph: RDF graph with namespace bindings
    
    Returns:
        Short name (e.g., "E7_Activity" from "http://www.cidoc-crm.org/cidoc-crm/E7_Activity")
    """
    if not uri or not isinstance(uri, str):
        return str(uri)
    
    # Try to get namespace prefix from graph
    try:
        parsed_uri = URIRef(uri)
        for prefix, namespace in graph.namespaces():
            if str(namespace) in uri:
                local_name = uri.replace(str(namespace), "")
                return f"{prefix}:{local_name}" if prefix else local_name
    except Exception:
        pass
    
    # Fallback: extract last part of URI
    if "#" in uri:
        return uri.split("#")[-1]
    elif "/" in uri:
        return uri.split("/")[-1]
    else:
        return uri


def parse_rdf_ontology(file_path: Path, file_format: Optional[str] = None) -> OntologySchema:
    """
    Parse RDF OWL ontology from file.
    
    Args:
        file_path: Path to the RDF/OWL file
        file_format: Optional format ('turtle', 'xml', 'json-ld', 'nt'), auto-detected if None
    
    Returns:
        OntologySchema object containing parsed ontology
    """
    logger.info(f"Parsing RDF file: {file_path}")
    
    # Auto-detect format if not specified
    if file_format is None:
        suffix = file_path.suffix.lower()
        format_map = {
            '.ttl': 'turtle',
            '.rdf': 'xml',
            '.owl': 'xml',
            '.jsonld': 'json-ld',
            '.json': 'json-ld',
            '.nt': 'nt',
        }
        file_format = format_map.get(suffix, 'turtle')
        logger.info(f"Auto-detected format: {file_format}")
    
    # Load RDF graph
    graph = Graph()
    try:
        graph.parse(str(file_path), format=file_format)
        logger.info(f"Loaded {len(graph)} triples from RDF file")
    except Exception as e:
        logger.error(f"Failed to parse RDF file: {e}")
        raise
    
    # Extract ontology URI
    ontology_uri = None
    ontology_name = None
    for s, p, o in graph.triples((None, RDF.type, OWL.Ontology)):
        ontology_uri = str(s)
        ontology_name = extract_short_name(ontology_uri, graph)
        break
    
    if not ontology_name:
        ontology_name = file_path.stem
    
    # Extract namespaces
    namespaces = {}
    for prefix, namespace in graph.namespaces():
        if prefix:  # Only include non-empty prefixes
            namespaces[prefix] = str(namespace)
    
    ontology = OntologySchema(name=ontology_name, uri=ontology_uri, namespaces=namespaces)
    
    # Extract classes
    logger.info("Extracting classes...")
    classes = _extract_classes(graph)
    for class_name, class_schema in classes.items():
        ontology.add_class(class_schema)
    logger.info(f"Found {len(classes)} classes")
    
    # Extract properties
    logger.info("Extracting properties...")
    object_properties = _extract_object_properties(graph)
    datatype_properties = _extract_datatype_properties(graph)
    
    all_properties = {**object_properties, **datatype_properties}
    for prop_name, prop_schema in all_properties.items():
        ontology.add_property(prop_schema)
        
        # Add properties to their domain classes
        if prop_schema.domains:
            # Properties with explicit domains
            for domain in prop_schema.domains:
                if domain in ontology.classes:
                    ontology.classes[domain].add_property(prop_schema)
        else:
            # Properties without explicit domains - infer from usage in the data
            # Find classes that use this property in the ontology
            inferred_domains = _infer_property_domains(graph, prop_schema.uri, ontology.classes)
            for domain in inferred_domains:
                if domain in ontology.classes:
                    ontology.classes[domain].add_property(prop_schema)
    
    logger.info(f"Found {len(object_properties)} object properties and {len(datatype_properties)} datatype properties")
    
    # Extract subclass relationships
    logger.info("Extracting subclass relationships...")
    subclass_rels = _extract_subclass_relationships(graph, ontology.classes)
    for rel in subclass_rels:
        ontology.add_relationship(rel)
    
    # Extract property relationships (object properties connecting classes)
    logger.info("Extracting property relationships...")
    property_rels = _extract_property_relationships(object_properties, ontology.classes)
    for rel in property_rels:
        ontology.add_relationship(rel)
    
    logger.info(f"Found {len(subclass_rels)} subclass relationships and {len(property_rels)} property relationships")
    
    return ontology


def _extract_classes(graph: Graph) -> dict:
    """Extract all OWL classes from the graph."""
    classes = {}
    
    # Query for all classes
    query = """
    SELECT DISTINCT ?class
    WHERE {
        ?class a owl:Class .
    }
    """
    
    for row in graph.query(query):
        class_uri = str(row[0])
        class_name = extract_short_name(class_uri, graph)
        
        # Get description
        description = None
        for desc in graph.objects(URIRef(class_uri), RDFS.comment):
            description = str(desc)
            break
        
        # Get label
        label = None
        for lbl in graph.objects(URIRef(class_uri), RDFS.label):
            label = str(lbl)
            break
        
        class_schema = ClassSchema(
            name=class_name,
            description=description or label,
            uri=class_uri
        )
        
        classes[class_name] = class_schema
    
    return classes


def _extract_object_properties(graph: Graph) -> dict:
    """Extract all object properties from the graph."""
    properties = {}
    
    # Query for object properties with domain and range
    query = """
    SELECT DISTINCT ?prop ?domain ?range
    WHERE {
        ?prop a owl:ObjectProperty .
        ?prop rdfs:domain ?domain .
        ?prop rdfs:range ?range .
    }
    """
    
    prop_data = {}
    for row in graph.query(query):
        prop_uri = str(row[0])
        domain_uri = str(row[1])
        range_uri = str(row[2])
        
        prop_name = extract_short_name(prop_uri, graph)
        domain_name = extract_short_name(domain_uri, graph)
        range_name = extract_short_name(range_uri, graph)
        
        if prop_uri not in prop_data:
            # Get property metadata
            description = None
            for desc in graph.objects(URIRef(prop_uri), RDFS.comment):
                description = str(desc)
                break
            
            label = None
            for lbl in graph.objects(URIRef(prop_uri), RDFS.label):
                label = str(lbl)
                break
            
            max_card = None
            for max_card_obj in graph.objects(URIRef(prop_uri), OWL.maxCardinality):
                try:
                    max_card = int(max_card_obj)
                except (ValueError, TypeError):
                    pass
                break
            
            min_card = None
            for min_card_obj in graph.objects(URIRef(prop_uri), OWL.minCardinality):
                try:
                    min_card = int(min_card_obj)
                except (ValueError, TypeError):
                    pass
                break
            
            prop_schema = PropertySchema(
                name=prop_name,
                property_type=PropertyType.OBJECT_PROPERTY,
                range=range_name,
                description=description or label,
                uri=prop_uri,
                max_cardinality=max_card,
                min_cardinality=min_card
            )
            prop_data[prop_uri] = prop_schema
        
        prop_data[prop_uri].add_domain(domain_name)
    
    # Convert to dict by property name
    for prop_uri, prop_schema in prop_data.items():
        properties[prop_schema.name] = prop_schema
    
    return properties


def _extract_datatype_properties(graph: Graph) -> dict:
    """Extract all datatype properties from the graph."""
    properties = {}
    
    # First, get all datatype properties with their ranges
    query_all = """
    SELECT DISTINCT ?prop ?range
    WHERE {
        ?prop a owl:DatatypeProperty .
        ?prop rdfs:range ?range .
    }
    """
    
    prop_data = {}
    for row in graph.query(query_all):
        prop_uri = str(row[0])
        range_uri = str(row[1])
        
        prop_name = extract_short_name(prop_uri, graph)
        
        # Extract datatype name
        range_name = extract_short_name(range_uri, graph)
        
        # Handle XSD datatypes
        if str(range_uri).startswith(str(XSD_NS)):
            # If extract_short_name didn't add xsd: prefix, add it
            if not range_name.startswith("xsd:"):
                range_name = f"xsd:{range_name}"
        # Handle rdf:langString
        elif str(range_uri) == "http://www.w3.org/1999/02/22-rdf-syntax-ns#langString":
            range_name = "rdf:langString"
        # Keep other types as extracted
        
        if prop_uri not in prop_data:
            # Get property metadata
            description = None
            for desc in graph.objects(URIRef(prop_uri), RDFS.comment):
                description = str(desc)
                break
            
            label = None
            for lbl in graph.objects(URIRef(prop_uri), RDFS.label):
                label = str(lbl)
                break
            
            max_card = None
            for max_card_obj in graph.objects(URIRef(prop_uri), OWL.maxCardinality):
                try:
                    max_card = int(max_card_obj)
                except (ValueError, TypeError):
                    pass
                break
            
            min_card = None
            for min_card_obj in graph.objects(URIRef(prop_uri), OWL.minCardinality):
                try:
                    min_card = int(min_card_obj)
                except (ValueError, TypeError):
                    pass
                break
            
            prop_schema = PropertySchema(
                name=prop_name,
                property_type=PropertyType.DATATYPE_PROPERTY,
                range=range_name,
                description=description or label,
                uri=prop_uri,
                max_cardinality=max_card,
                min_cardinality=min_card
            )
            prop_data[prop_uri] = prop_schema
    
    # Now get domains for each property (may have multiple or none)
    for prop_uri, prop_schema in prop_data.items():
        domains = list(graph.objects(URIRef(prop_uri), RDFS.domain))
        if domains:
            for domain_uri in domains:
                domain_name = extract_short_name(str(domain_uri), graph)
                prop_schema.add_domain(domain_name)
    
    # Convert to dict by property name
    for prop_uri, prop_schema in prop_data.items():
        properties[prop_schema.name] = prop_schema
    
    return properties


def _infer_property_domains(graph: Graph, property_uri: str, classes: dict) -> list:
    """
    Infer domain classes for a property by looking at actual usage in the data.
    
    Args:
        graph: RDF graph
        property_uri: URI of the property
        classes: Dictionary of known classes
    
    Returns:
        List of class names that use this property
    """
    inferred_domains = []
    property_ref = URIRef(property_uri)
    
    # Find all subjects that use this property
    # Then check their rdf:type to see which classes they belong to
    for subject, obj in graph.subject_objects(property_ref):
        # Get types of this subject
        types = list(graph.objects(URIRef(subject), RDF.type))
        for type_uri in types:
            type_name = extract_short_name(str(type_uri), graph)
            # Check if it's a known class (not owl:NamedIndividual, etc.)
            if type_name in classes and type_name not in inferred_domains:
                inferred_domains.append(type_name)
    
    return inferred_domains


def _extract_subclass_relationships(graph: Graph, classes: dict) -> list:
    """Extract subclass relationships."""
    relationships = []
    
    query = """
    SELECT DISTINCT ?sub ?super
    WHERE {
        ?sub rdfs:subClassOf ?super .
    }
    """
    
    for row in graph.query(query):
        sub_uri = str(row[0])
        super_uri = str(row[1])
        
        sub_name = extract_short_name(sub_uri, graph)
        super_name = extract_short_name(super_uri, graph)
        
        # Only include if both classes are in our class list
        if sub_name in classes and super_name in classes:
            rel = Relationship(
                from_class=sub_name,
                to_class=super_name,
                relationship_type="subclass"
            )
            relationships.append(rel)
            
            # Update class hierarchies
            classes[sub_name].add_superclass(super_name)
            classes[super_name].add_subclass(sub_name)
    
    return relationships


def _extract_property_relationships(object_properties: dict, classes: dict) -> list:
    """Extract relationships from object properties (domain -> range)."""
    relationships = []
    
    for prop_name, prop_schema in object_properties.items():
        if prop_schema.property_type == PropertyType.OBJECT_PROPERTY:
            range_name = prop_schema.range
            
            # Only create relationship if range is a known class
            if range_name in classes:
                # Create relationship from each domain class
                for domain_name in prop_schema.domains:
                    if domain_name in classes:
                        rel = Relationship(
                            from_class=domain_name,
                            to_class=range_name,
                            relationship_type="object_property",
                            property_name=prop_name,
                            description=prop_schema.description
                        )
                        relationships.append(rel)
    
    return relationships

