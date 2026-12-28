"""Import all module models so SQLAlchemy metadata / Alembic autogenerate see them."""

from app.modules.audit import models as audit_models  # noqa: F401
from app.modules.backup import models as backup_models  # noqa: F401
from app.modules.documents import models as documents_models  # noqa: F401
from app.modules.identity import models as identity_models  # noqa: F401
from app.modules.master_data import models as master_data_models  # noqa: F401
from app.modules.workspace import models as workspace_models  # noqa: F401
