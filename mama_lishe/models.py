from datetime import datetime, date
from db import Base
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Date
from sqlalchemy.orm import relationship


class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(Integer, primary_key=True)
    phone_number = Column(String, unique=True, nullable=False)
    name = Column(String)
    lightning_address = Column(String)
    payment_preference = Column(String, default="both")
    sats_balance = Column(Integer, default=0)
    is_onboarded = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    items = relationship("Item", back_populates="vendor", cascade="all, delete")
    sales = relationship("Sale", back_populates="vendor", cascade="all, delete")


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    name = Column(String, nullable=False)
    price = Column(Float, nullable=False)

    vendor = relationship("Vendor", back_populates="items")
    sales = relationship("Sale", back_populates="item")


class Sale(Base):
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    total_price = Column(Float, nullable=False)
    is_credit = Column(Boolean, default=False)
    worker_phone = Column(String, nullable=True)
    is_paid = Column(Boolean, default=False)
    sale_date = Column(Date, default=date.today)
    created_at = Column(DateTime, default=datetime.utcnow)

    vendor = relationship("Vendor", back_populates="sales")
    item = relationship("Item", back_populates="sales")
    payment = relationship("Payment", back_populates="sale", uselist=False)


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True)
    sale_id = Column(Integer, ForeignKey("sales.id"), nullable=False)
    amount_paid = Column(Float, nullable=False)
    paid_at = Column(DateTime, default=datetime.utcnow)

    sale = relationship("Sale", back_populates="payment")
