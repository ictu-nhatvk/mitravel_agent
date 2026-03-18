from extensions.ext_database import db
from models import StringUUID


class Industry(db.Model):
    __tablename__ = 'industries'
    __table_args__ = (
        db.PrimaryKeyConstraint('id', name='industry_pkey'),
    )

    id = db.Column(StringUUID, server_default=db.text('uuid_generate_v4()'))
    name_i18n = db.Column(db.JSON, nullable=False, server_default=db.text("'{}'::jsonb"))
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.text('CURRENT_TIMESTAMP(0)'))
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.text('CURRENT_TIMESTAMP(0)'))

