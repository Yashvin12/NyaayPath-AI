from app.db.database import Base
from app.models.user import User
from app.models.case import Case
from app.models.case_step_progress import CaseStepProgress
from app.models.conversation import Conversation
from app.models.legal_document import LegalDocument

# This __init__.py is crucial. 
# It imports all models so Alembic can discover them when it builds the database tables.
