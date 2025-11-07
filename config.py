"""
Configuration management for RDF schema documentation tool.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class Config:
    """Configuration for RDF schema extraction and documentation generation."""
    
    input_path: Path
    input_format: Optional[str] = None  # 'turtle', 'xml', 'json-ld', 'nt', or None for auto-detect
    output_dir: Path = Path("./schema-docs")
    output_formats: List[str] = None  # ['text', 'uml', 'json', 'yaml']
    ontology_name: Optional[str] = None  # Custom name for the ontology (overrides extracted name)
    
    def __post_init__(self):
        """Normalize paths and set defaults."""
        self.input_path = Path(self.input_path)
        self.output_dir = Path(self.output_dir)
        
        if self.output_formats is None:
            self.output_formats = ['text', 'uml', 'json', 'yaml']
        
        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)

