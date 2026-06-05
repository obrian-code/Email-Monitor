from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from monitor.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="readonly")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
        }


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), default="")
    user = Column(String(255), nullable=False)
    password = Column(String(255), nullable=False)
    server = Column(String(255), default="imap.gmail.com")
    port = Column(Integer, default=993)
    ssl = Column(Boolean, default=True)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    emails = relationship("Email", back_populates="account", cascade="all, delete-orphan")
    bounces = relationship("Bounce", back_populates="account", cascade="all, delete-orphan")
    health_checks = relationship("HealthCheck", back_populates="account", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "user": self.user,
            "password": self.password,
            "server": self.server,
            "port": self.port,
            "ssl": self.ssl,
            "active": self.active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Email(Base):
    __tablename__ = "emails"

    id = Column(Integer, primary_key=True)
    uid = Column(String(255), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    sender = Column(String(255))
    subject = Column(Text)
    body = Column(Text, default="")
    category = Column(String(50), default="normal")
    notified = Column(Boolean, default=False)
    received_at = Column(DateTime, nullable=True)
    processed_at = Column(DateTime, default=datetime.utcnow)

    account = relationship("Account", back_populates="emails")

    def to_dict(self):
        return {
            "id": self.id,
            "uid": self.uid,
            "account_id": self.account_id,
            "sender": self.sender,
            "subject": self.subject,
            "body": (self.body[:200] + "...") if self.body and len(self.body) > 200 else (self.body or ""),
            "category": self.category,
            "notified": self.notified,
            "received_at": self.received_at.isoformat() if self.received_at else None,
            "processed_at": self.processed_at.isoformat() if self.processed_at else None,
            "account_email": self.account.user if self.account else None,
        }


class Bounce(Base):
    __tablename__ = "bounces"

    id = Column(Integer, primary_key=True)
    uid = Column(String(255))
    account_id = Column(Integer, ForeignKey("accounts.id"))
    sender = Column(String(255))
    recipient = Column(String(255), default="")
    subject = Column(Text)
    bounce_type = Column(String(50), default="unknown")
    reason = Column(Text, default="")
    detected_at = Column(DateTime, default=datetime.utcnow)

    account = relationship("Account", back_populates="bounces")

    def to_dict(self):
        return {
            "id": self.id,
            "uid": self.uid,
            "account_id": self.account_id,
            "sender": self.sender,
            "recipient": self.recipient,
            "subject": self.subject,
            "bounce_type": self.bounce_type,
            "reason": self.reason,
            "detected_at": self.detected_at.isoformat() if self.detected_at else None,
            "account_email": self.account.user if self.account else None,
        }


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True)
    level = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    account = Column(String(255), default="")
    resolved = Column(Boolean, default=False)
    resolved_by = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "level": self.level,
            "message": self.message,
            "account": self.account,
            "resolved": self.resolved,
            "resolved_by": self.resolved_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class HealthCheck(Base):
    __tablename__ = "health_checks"

    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    status = Column(String(50))
    latency_ms = Column(Integer, default=0)
    consecutive_errors = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    checked_at = Column(DateTime, default=datetime.utcnow)

    account = relationship("Account", back_populates="health_checks")

    def to_dict(self):
        return {
            "id": self.id,
            "account_id": self.account_id,
            "status": self.status,
            "latency_ms": self.latency_ms or 0,
            "consecutive_errors": self.consecutive_errors,
            "error_message": self.error_message,
            "checked_at": self.checked_at.isoformat() if self.checked_at else None,
            "account_email": self.account.user if self.account else None,
        }


class Filter(Base):
    __tablename__ = "filters"

    id = Column(Integer, primary_key=True)
    category = Column(String(50), nullable=False)
    field = Column(String(20), nullable=False)
    value = Column(String(255), nullable=False)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "category": self.category,
            "field": self.field,
            "value": self.value,
            "enabled": self.enabled,
        }

    def as_rule(self):
        return {"field": self.field, "value": self.value.lower()} if self.enabled else None


class Setting(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, default="")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "key": self.key,
            "value": self.value,
        }


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=True)
    username = Column(String(100), default="")
    action = Column(String(100), nullable=False)
    resource = Column(String(100), default="")
    resource_id = Column(Integer, nullable=True)
    details = Column(Text, default="")
    ip_address = Column(String(45), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "action": self.action,
            "resource": self.resource,
            "resource_id": self.resource_id,
            "details": self.details,
            "ip_address": self.ip_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
