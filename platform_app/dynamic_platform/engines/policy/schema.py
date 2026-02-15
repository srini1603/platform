"""
Policy storage model. One row in policy = one atomic rule.
Uses CRUD Base so policy tables are created with the rest of the platform.
"""
from sqlalchemy import Column, String, Boolean, Integer, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from dynamic_platform.engines.crud.schema import Base


# Effect: allow | deny
# Action: read | create | update | delete
# Resource: record | field | module | attachment | ...
# Subject: role | user | attribute
# Operator: = | != | IN | NOT_IN | > | <
# RHS: literal | context | record
# Field permission: read | write | deny


class Policy(Base):
    __tablename__ = "policy"

    id = Column(String(50), primary_key=True)
    module_id = Column(String(50), nullable=True)  # NULL = global
    name = Column(String(100), nullable=False)
    description = Column(Text)

    effect = Column(String(20), nullable=False)  # 'allow' | 'deny'
    action = Column(String(20), nullable=False)  # 'read' | 'create' | 'update' | 'delete'
    resource = Column(String(50), nullable=False)

    priority = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    subjects = relationship("PolicySubject", back_populates="policy", cascade="all, delete-orphan")
    conditions = relationship("PolicyCondition", back_populates="policy", cascade="all, delete-orphan")
    field_permissions = relationship(
        "PolicyFieldPermission", back_populates="policy", cascade="all, delete-orphan"
    )


class PolicySubject(Base):
    __tablename__ = "policy_subject"

    id = Column(String(50), primary_key=True)
    policy_id = Column(String(50), ForeignKey("policy.id", ondelete="CASCADE"), nullable=False)

    subject_type = Column(String(20), nullable=False)  # 'role' | 'user' | 'attribute'
    subject_key = Column(String(50), nullable=False)
    subject_value = Column(String(100), nullable=True)

    policy = relationship("Policy", back_populates="subjects")


class PolicyCondition(Base):
    __tablename__ = "policy_condition"

    id = Column(String(50), primary_key=True)
    policy_id = Column(String(50), ForeignKey("policy.id", ondelete="CASCADE"), nullable=False)

    lhs = Column(String(100), nullable=False)
    operator = Column(String(20), nullable=False)  # '=', '!=', 'IN', 'NOT_IN', '>', '<'
    rhs_type = Column(String(20), nullable=False)  # 'literal' | 'context' | 'record'
    rhs_value = Column(String(100), nullable=True)

    policy = relationship("Policy", back_populates="conditions")


class PolicyFieldPermission(Base):
    __tablename__ = "policy_field_permission"

    id = Column(String(50), primary_key=True)
    policy_id = Column(String(50), ForeignKey("policy.id", ondelete="CASCADE"), nullable=False)

    field_name = Column(String(100), nullable=False)
    permission = Column(String(20), nullable=False)  # 'read' | 'write' | 'deny'

    policy = relationship("Policy", back_populates="field_permissions")
