from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()
class PolicySchema(Base):
    __tablename__ = "policy"

    id = Column(String, primary_key=True)
    module_id = Column(String)
    name = Column(String)
    description = Column(String)
