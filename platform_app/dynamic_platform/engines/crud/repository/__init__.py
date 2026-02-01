from sqlalchemy.orm import Session
from .modules import ModuleRepositoryMixin
from .fields import FieldRepositoryMixin
from .records import RecordRepositoryMixin
from .picklists import PicklistRepositoryMixin
from .layouts import LayoutRepositoryMixin
from .formulas import FormulaRepositoryMixin

class CrudRepository(
    ModuleRepositoryMixin,
    FieldRepositoryMixin,
    RecordRepositoryMixin,
    PicklistRepositoryMixin,
    LayoutRepositoryMixin,
    FormulaRepositoryMixin
):
    def __init__(self, session: Session):
        self.session = session
