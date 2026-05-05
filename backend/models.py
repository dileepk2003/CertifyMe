from datetime import datetime, timezone, timedelta
import secrets
from flask_login import UserMixin
from backend.extensions import db, bcrypt


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id            = db.Column(db.Integer, primary_key=True)
    full_name     = db.Column(db.String(120), nullable=False)
    email         = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at    = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    opportunities = db.relationship(
        "Opportunity", back_populates="owner",
        cascade="all, delete-orphan", lazy="dynamic"
    )

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode("utf-8")

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {"id": self.id, "full_name": self.full_name, "email": self.email}


class Opportunity(db.Model):
    __tablename__ = "opportunities"

    id                   = db.Column(db.Integer, primary_key=True)
    owner_id             = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name                 = db.Column(db.String(200), nullable=False)
    category             = db.Column(db.String(50),  nullable=False)
    duration             = db.Column(db.String(100), nullable=False)
    start_date           = db.Column(db.String(50),  nullable=False)
    description          = db.Column(db.Text,        nullable=False)
    skills_to_gain       = db.Column(db.Text,        nullable=False)
    future_opportunities = db.Column(db.Text,        nullable=False)
    max_applicants       = db.Column(db.Integer,     nullable=True)
    created_at           = db.Column(db.DateTime,    default=lambda: datetime.now(timezone.utc))

    owner = db.relationship("User", back_populates="opportunities")

    VALID_CATEGORIES = {"Technology", "Business", "Design", "Marketing", "Data Science", "Other"}

    def to_dict(self):
        return {
            "id":                   self.id,
            "name":                 self.name,
            "category":             self.category,
            "duration":             self.duration,
            "start_date":           self.start_date,
            "description":          self.description,
            "skills_to_gain":       self.skills_to_gain,
            "future_opportunities": self.future_opportunities,
            "max_applicants":       self.max_applicants,
            "created_at":           self.created_at.isoformat(),
        }


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    token      = db.Column(db.String(128), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used       = db.Column(db.Boolean, default=False)

    user = db.relationship("User")

    @staticmethod
    def generate_for(user, hours=1):
        token = secrets.token_urlsafe(64)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=hours)
        record = PasswordResetToken(user_id=user.id, token=token, expires_at=expires_at)
        db.session.add(record)
        db.session.commit()
        return record

    def is_expired(self):
        return datetime.now(timezone.utc) > self.expires_at.replace(tzinfo=timezone.utc)