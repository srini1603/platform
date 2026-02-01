# engines/crud/schema.py
from sqlalchemy import Column, String, Boolean, Integer, Text, DateTime, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()
MAX_COLUMNS = 50

FIELD_TYPE_CHOICES = [
    ('text', 'Text'),
    ('number', 'Number'),
    ('email', 'Email'),
    ('date', 'Date'),
    ('boolean', 'Boolean'),
    ('select', 'Select'),
    ('multiselect', 'Multi-Select'),
    ('textarea', 'Textarea'),
    ('url', 'URL'),
    ('file', 'File'),
    ('image', 'Image'),
    ('decimal', 'Decimal'),
    ('phone', 'Phone'),
    ('currency', 'Currency'),
    ('percentage', 'Percentage'),
    ('time', 'Time'),
    ('datetime', 'DateTime'),
    ('lookup', 'Lookup'),
    ('related_records', 'Related Records'),
    ('formula', 'Formula'),
]


class Module(Base):
    __tablename__ = "modules"

    id = Column(String(50), primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    created_by = Column(String(50), nullable=False)
    updated_by = Column(String(50), nullable=False)

    # Relationships
    layouts = relationship("Layout", back_populates="module_rel")
    fields = relationship("Field", back_populates="module_rel")


class Layout(Base):
    __tablename__ = "layouts"

    id = Column(String(50), primary_key=True)
    module_id = Column(String(50), ForeignKey("modules.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    is_default = Column(Boolean, default=False)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    created_by = Column(String(50), nullable=False)
    updated_by = Column(String(50), nullable=False)

    # Relationships
    module_rel = relationship("Module", back_populates="layouts")
    fields = relationship("Field", back_populates="layout_rel")


class Field(Base):
    __tablename__ = "fields"

    id = Column(String(50), primary_key=True)
    module_id = Column(String(50), ForeignKey("modules.id"), nullable=False)
    layout_id = Column(String(50), ForeignKey("layouts.id"), nullable=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)  # text, number, boolean, date, etc.
    description = Column(Text)
    column_name = Column(String(100), nullable=False)  # Maps to actual column in records table
    required = Column(Boolean, default=False)
    default_value = Column(Text)  # Store default values as string
    validation_rules = Column(Text)  # Store validation rules as JSON string
    field_metadata = Column(Text)  # Store field-specific metadata as JSON string
    display_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    created_by = Column(String(50), nullable=False)
    updated_by = Column(String(50), nullable=False)

    # Relationships
    module_rel = relationship("Module", back_populates="fields")
    layout_rel = relationship("Layout", back_populates="fields")


class Record(Base):
    __tablename__ = "records"

    id = Column(String(50), primary_key=True)
    module_id = Column(String(50), ForeignKey("modules.id"), nullable=False)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    created_by = Column(String(50), nullable=False)
    updated_by = Column(String(50), nullable=False)

    # Dynamic data columns for flexible field storage
    column_1 = Column(Text)
    column_2 = Column(Text)
    column_3 = Column(Text)
    column_4 = Column(Text)
    column_5 = Column(Text)
    column_6 = Column(Text)
    column_7 = Column(Text)
    column_8 = Column(Text)
    column_9 = Column(Text)
    column_10 = Column(Text)
    column_11 = Column(Text)
    column_12 = Column(Text)
    column_13 = Column(Text)
    column_14 = Column(Text)
    column_15 = Column(Text)
    column_16 = Column(Text)
    column_17 = Column(Text)
    column_18 = Column(Text)
    column_19 = Column(Text)
    column_20 = Column(Text)
    column_21 = Column(Text)
    column_22 = Column(Text)
    column_23 = Column(Text)
    column_24 = Column(Text)
    column_25 = Column(Text)
    column_26 = Column(Text)
    column_27 = Column(Text)
    column_28 = Column(Text)
    column_29 = Column(Text)
    column_30 = Column(Text)
    column_31 = Column(Text)
    column_32 = Column(Text)
    column_33 = Column(Text)
    column_34 = Column(Text)
    column_35 = Column(Text)
    column_36 = Column(Text)
    column_37 = Column(Text)
    column_38 = Column(Text)
    column_39 = Column(Text)
    column_40 = Column(Text)
    column_41 = Column(Text)
    column_42 = Column(Text)
    column_43 = Column(Text)
    column_44 = Column(Text)
    column_45 = Column(Text)
    column_46 = Column(Text)
    column_47 = Column(Text)
    column_48 = Column(Text)
    column_49 = Column(Text)
    column_50 = Column(Text)

    # Indexes for better performance
    __table_args__ = (
        Index('idx_records_module_id', 'module_id'),
        Index('idx_records_created_at', 'created_at'),
        Index('idx_records_updated_at', 'updated_at'),
        Index('idx_records_created_by', 'created_by'),
        # Add more indexes as needed for common queries
    )

    # Relationships
    module_rel = relationship("Module")

class Formula(Base):
    __tablename__ = "formulas"

    id = Column(String(50), primary_key=True)
    module_id = Column(String(50), ForeignKey("modules.id"), nullable=False)
    field_id = Column(String(50), ForeignKey("fields.id"), nullable=False)
    formula = Column(Text, nullable=False)
    return_type = Column(String(50), nullable=False)
    decimal_places = Column(String(50), nullable=True)
    
    created_at = Column(DateTime, nullable=False)
    created_by = Column(String(50), nullable=False)

    # Relationships
    module_rel = relationship("Module")
    field_rel = relationship("Field")

class PickList(Base):
    __tablename__ = "picklists"

    id = Column(String(50), primary_key=True)
    module_id = Column(String(50), ForeignKey("modules.id"), nullable=False)
    field_id = Column(String(50), ForeignKey("fields.id"), nullable=False)
    value = Column(String, nullable=False)
    display_order = Column(Integer, default=0)
    created_at = Column(DateTime, nullable=False)
    created_by = Column(String(50), nullable=False)

    # Relationships
    module_rel = relationship("Module")
    field_rel = relationship("Field")


class RelatedRecord(Base):
    __tablename__ = "related_records"

    id = Column(String(50), primary_key=True)
    module_id = Column(String(50), ForeignKey("modules.id"), nullable=False)
    record_id = Column(String(50), ForeignKey("records.id"), nullable=False)
    related_module_id = Column(String(50), ForeignKey("modules.id"), nullable=False)
    related_record_id = Column(String(50), ForeignKey("records.id"), nullable=False)
    relationship_type = Column(String(50), nullable=False)  # one-to-one, one-to-many, many-to-many
    display_value = Column(String(255))
    created_at = Column(DateTime, nullable=False)
    created_by = Column(String(50), nullable=False)

    # Indexes
    __table_args__ = (
        Index('idx_related_module_record', 'module_id', 'record_id'),
        Index('idx_related_related_module', 'related_module_id'),
    )

    # Relationships
    module_rel = relationship("Module", foreign_keys=[module_id])
    record_rel = relationship("Record", foreign_keys=[record_id])
    related_module_rel = relationship("Module", foreign_keys=[related_module_id])
    related_record_rel = relationship("Record", foreign_keys=[related_record_id])



