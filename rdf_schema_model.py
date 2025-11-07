"""
Data model classes for representing RDF OWL ontology schema information.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict
from enum import Enum


class PropertyType(Enum):
    """Property type in OWL."""
    OBJECT_PROPERTY = "ObjectProperty"
    DATATYPE_PROPERTY = "DatatypeProperty"


@dataclass
class PropertySchema:
    """Schema definition for a property (object or datatype)."""
    name: str
    property_type: PropertyType
    range: str  # Class name for object properties, XSD datatype for datatype properties
    domains: List[str] = field(default_factory=list)  # Can have multiple domains
    description: Optional[str] = None
    max_cardinality: Optional[int] = None
    min_cardinality: Optional[int] = None
    uri: Optional[str] = None  # Full URI of the property
    
    def __str__(self) -> str:
        """String representation of property."""
        type_str = self.property_type.value
        range_str = self.range
        desc_str = f" - {self.description}" if self.description else ""
        return f"{self.name}: {type_str} -> {range_str}{desc_str}"
    
    def add_domain(self, domain: str) -> None:
        """Add a domain class to the property."""
        if domain not in self.domains:
            self.domains.append(domain)


@dataclass
class Relationship:
    """Represents a relationship between classes."""
    from_class: str
    to_class: str
    relationship_type: str  # "subclass", "object_property", etc.
    property_name: Optional[str] = None  # For property relationships
    description: Optional[str] = None
    
    def __str__(self) -> str:
        """String representation of relationship."""
        if self.property_name:
            return f"{self.from_class} --[{self.property_name}]--> {self.to_class}"
        return f"{self.from_class} --[{self.relationship_type}]--> {self.to_class}"


@dataclass
class ClassSchema:
    """Schema definition for an OWL class."""
    name: str
    properties: List[PropertySchema] = field(default_factory=list)
    description: Optional[str] = None
    superclasses: List[str] = field(default_factory=list)  # Classes this extends
    subclasses: List[str] = field(default_factory=list)  # Classes that extend this
    uri: Optional[str] = None  # Full URI of the class
    
    def get_property(self, property_name: str) -> Optional[PropertySchema]:
        """Get a property by name."""
        for prop in self.properties:
            if prop.name == property_name:
                return prop
        return None
    
    def add_property(self, property: PropertySchema) -> None:
        """Add a property to the class."""
        self.properties.append(property)
    
    def add_superclass(self, superclass: str) -> None:
        """Add a superclass."""
        if superclass not in self.superclasses:
            self.superclasses.append(superclass)
    
    def add_subclass(self, subclass: str) -> None:
        """Add a subclass."""
        if subclass not in self.subclasses:
            self.subclasses.append(subclass)
    
    def __str__(self) -> str:
        """String representation of class."""
        desc_str = f" - {self.description}" if self.description else ""
        return f"Class: {self.name}{desc_str} ({len(self.properties)} properties)"


@dataclass
class OntologySchema:
    """Complete ontology schema model containing all classes."""
    name: Optional[str] = None
    uri: Optional[str] = None
    classes: Dict[str, ClassSchema] = field(default_factory=dict)
    properties: Dict[str, PropertySchema] = field(default_factory=dict)  # All properties by name
    relationships: List[Relationship] = field(default_factory=list)
    namespaces: Dict[str, str] = field(default_factory=dict)  # Prefix -> URI mapping
    
    def add_class(self, class_schema: ClassSchema) -> None:
        """Add a class to the ontology."""
        self.classes[class_schema.name] = class_schema
    
    def get_class(self, class_name: str) -> Optional[ClassSchema]:
        """Get a class by name."""
        return self.classes.get(class_name)
    
    def add_property(self, property_schema: PropertySchema) -> None:
        """Add a property to the ontology."""
        self.properties[property_schema.name] = property_schema
    
    def get_property(self, property_name: str) -> Optional[PropertySchema]:
        """Get a property by name."""
        return self.properties.get(property_name)
    
    def add_relationship(self, relationship: Relationship) -> None:
        """Add an ontology-level relationship."""
        self.relationships.append(relationship)
    
    def get_all_relationships(self) -> List[Relationship]:
        """Get all relationships (subclass and property relationships)."""
        return self.relationships
    
    def get_statistics(self) -> Dict:
        """Get statistics about the ontology."""
        total_properties = sum(len(cls.properties) for cls in self.classes.values())
        total_relationships = len(self.get_all_relationships())
        
        object_properties = sum(
            1 for prop in self.properties.values()
            if prop.property_type == PropertyType.OBJECT_PROPERTY
        )
        datatype_properties = sum(
            1 for prop in self.properties.values()
            if prop.property_type == PropertyType.DATATYPE_PROPERTY
        )
        
        return {
            "class_count": len(self.classes),
            "property_count": len(self.properties),
            "object_property_count": object_properties,
            "datatype_property_count": datatype_properties,
            "total_properties_on_classes": total_properties,
            "relationship_count": total_relationships,
            "classes": list(self.classes.keys())
        }
    
    def __str__(self) -> str:
        """String representation of ontology."""
        stats = self.get_statistics()
        name_str = f"Ontology: {self.name}\n" if self.name else ""
        return (f"{name_str}Classes: {stats['class_count']}, "
                f"Properties: {stats['property_count']}, "
                f"Relationships: {stats['relationship_count']}")

