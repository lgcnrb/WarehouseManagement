# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Database models. Stock quantity is not stored; it is computed from the movement ledger (Movement)."""
import json
from datetime import date, datetime
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class PriceChange(Base):
    __tablename__ = "price_change"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    old_price: Mapped[float | None] = mapped_column(Float)
    new_price: Mapped[float | None] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(3))
    username: Mapped[str] = mapped_column(String(80))


class Warehouse(Base):
    __tablename__ = "warehouse"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)  # ANA (main), KUCUK (line-side), YOLDA (in transit), EKIPMAN (equipment)
    name: Mapped[str] = mapped_column(String(80))


class Location(Base):
    __tablename__ = "location"
    __table_args__ = (UniqueConstraint("warehouse_id", "code"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouse.id"))
    code: Mapped[str] = mapped_column(String(30))
    kind: Mapped[str] = mapped_column(String(12), default="NORMAL")  # NORMAL|GIRIS (receiving)|TRANSIT|KARANTINA (quarantine)|ALAN (area)
    # False: taken out of use (a shelf with history is never deleted); not listed, no movement can be written to it
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    warehouse: Mapped[Warehouse] = relationship(lazy="joined")

    @property
    def full_code(self) -> str:
        return f"{self.warehouse.code}:{self.code}"


class Category(Base):
    __tablename__ = "category"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    prefix: Mapped[str] = mapped_column(String(16), default="")     # stock code prefix: KNV → KNV-0001 or 01.1.01 → 01.1.01-0001
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("category.id"), nullable=True)
    family: Mapped[str] = mapped_column(String(80), default="", server_default="")
    fields_json: Mapped[str] = mapped_column(Text, default="[]")  # [{"key","label","type","unit"}]

    @property
    def fields(self) -> list[dict]:
        return json.loads(self.fields_json or "[]")

    @fields.setter
    def fields(self, value: list[dict]):
        self.fields_json = json.dumps(value, ensure_ascii=False)


class Supplier(Base):
    __tablename__ = "supplier"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    phone: Mapped[str] = mapped_column(String(40), default="")
    email: Mapped[str] = mapped_column(String(80), default="")
    lead_days: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)      # inactive: not offered for new products


class PickValue(Base):
    """Shared pick-list value (brand, text value of a technical property): picked from the list, never typed freely."""
    __tablename__ = "pick_value"
    __table_args__ = (UniqueConstraint("kind", "value"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(80), index=True)       # "brand" | "spec:<property>"
    value: Mapped[str] = mapped_column(String(120))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[str] = mapped_column(String(60), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Product(Base):
    __tablename__ = "product"
    __table_args__ = (UniqueConstraint("brand", "code"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    # Unique stock code (KNV-0001): assigned by the system, never changes; everyone works with it (labels, QR, screens).
    sku: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True)
    # The company's IFS code: optional, everyone sees it, the administrator approves it. Entered by others → a request
    # that waits for the administrator's approval. Unique when filled in (partial index, schema 28).
    ifs: Mapped[str] = mapped_column(String(40), default="", server_default="")
    ifs_request: Mapped[str] = mapped_column(String(40), default="", server_default="")
    ifs_request_by: Mapped[str] = mapped_column(String(40), default="", server_default="")
    ifs_request_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    brand: Mapped[str] = mapped_column(String(60), default="")
    code: Mapped[str] = mapped_column(String(100))          # maker code (model); = sku when the model is not known
    name: Mapped[str] = mapped_column(String(160), default="")
    category_id: Mapped[int | None] = mapped_column(ForeignKey("category.id"), nullable=True)
    unit: Mapped[str] = mapped_column(String(16), default="adet")
    description: Mapped[str] = mapped_column(String(300), default="")
    specs_json: Mapped[str] = mapped_column(Text, default="{}")
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("supplier.id"), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    photo: Mapped[str] = mapped_column(String(200), default="")        # file name under data folder/foto
    photo2: Mapped[str] = mapped_column(String(200), default="")       # second photo (e.g. label / mounting side)
    photo3: Mapped[str] = mapped_column(String(200), default="", server_default="")       # third photo (e.g. supplier's label)
    shelf_life_months: Mapped[int] = mapped_column(Integer, default=0)  # shelf life (months); 0 = not tracked
    has_expiry: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    consumable: Mapped[str] = mapped_column(String(60), default="", server_default="")    # sarf type ("" = not consumable)
    inactive_reason: Mapped[str] = mapped_column(String(240), default="", server_default="")   # why it was deactivated  # NULL: legacy product
    category: Mapped[Category | None] = relationship(lazy="joined")
    supplier: Mapped[Supplier | None] = relationship(lazy="joined")

    @property
    def specs(self) -> dict:
        return json.loads(self.specs_json or "{}")

    @specs.setter
    def specs(self, value: dict):
        self.specs_json = json.dumps(value, ensure_ascii=False)

    @property
    def title(self) -> str:
        return self.name or self.code


class Machine(Base):
    """Machine / line list: in usage records the machine is only chosen from here (so reports are not split)."""
    __tablename__ = "machine"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    line: Mapped[str] = mapped_column(String(60), default="")          # production line / department (e.g. Hat 1)
    station: Mapped[str] = mapped_column(String(60), default="", server_default="")       # position on the line (e.g. "1. istasyon")
    maker: Mapped[str] = mapped_column(String(60), default="", server_default="")         # manufacturer of the machine
    model: Mapped[str] = mapped_column(String(80), default="", server_default="")
    serial: Mapped[str] = mapped_column(String(60), default="", server_default="")        # serial number
    # nameplate (the label on the machine): information only
    year: Mapped[str] = mapped_column(String(40), default="", server_default="")
    asset_no: Mapped[str] = mapped_column(String(40), default="", server_default="")
    power: Mapped[str] = mapped_column(String(40), default="", server_default="")
    voltage: Mapped[str] = mapped_column(String(40), default="", server_default="")
    current: Mapped[str] = mapped_column(String(40), default="", server_default="")
    frequency: Mapped[str] = mapped_column(String(40), default="", server_default="")
    air: Mapped[str] = mapped_column(String(40), default="", server_default="")
    weight: Mapped[str] = mapped_column(String(40), default="", server_default="")
    photo: Mapped[str] = mapped_column(String(200), default="", server_default="")    # nameplate photo (data folder/foto)
    # nameplate properties {property: value}, flexible (services/nameplate); the 8 columns above are legacy (schema 22)
    plate_json: Mapped[str] = mapped_column(Text, default="{}", server_default="{}")

    @property
    def plate(self) -> dict:
        return json.loads(self.plate_json or "{}")

    @plate.setter
    def plate(self, value: dict):
        self.plate_json = json.dumps(value or {}, ensure_ascii=False)
    note: Mapped[str] = mapped_column(String(200), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class MachinePart(Base):
    """Parts that fit a machine (defined by hand; also learned through use)."""
    __tablename__ = "machine_part"
    __table_args__ = (UniqueConstraint("machine_id", "product_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    source: Mapped[str] = mapped_column(String(12), default="elle")    # manual | usage
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    # planned replacement: None = not set, 0 = not replaced periodically, N = every N days (notified when due)
    interval_days: Mapped[int | None] = mapped_column(Integer, nullable=True)


class ProductAlt(Base):
    """Equivalent-part link (stored in both directions)."""
    __tablename__ = "product_alt"
    __table_args__ = (UniqueConstraint("product_id", "alt_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    alt_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)


class PurchaseOrder(Base):
    """Order. The received quantity is computed from the 'Add stock' movements linked to the order (cancellations deducted)."""
    __tablename__ = "purchase_order"
    id: Mapped[int] = mapped_column(primary_key=True)
    no: Mapped[str] = mapped_column(String(30), unique=True)
    supplier: Mapped[str] = mapped_column(String(80), default="")
    status: Mapped[str] = mapped_column(String(10), default="ACIK")     # ACIK (open) | KAPALI (closed) | IPTAL (cancelled) (received is computed)
    expected: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    note: Mapped[str] = mapped_column(String(200), default="")
    user: Mapped[str] = mapped_column(String(40), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class PurchaseLine(Base):
    __tablename__ = "purchase_line"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("purchase_order.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    qty: Mapped[float] = mapped_column(Float)


class StockCount(Base):
    """Count order for a shelf. status: OPEN (opened, to be counted) · COUNTED (counted, difference awaiting approval) ·
    CLOSED (closed) · CANCELLED. Rows store the system quantity at the time of counting."""
    __tablename__ = "stock_count"
    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("location.id"), index=True)
    status: Mapped[str] = mapped_column(String(10), default="OPEN", index=True)
    opened_by: Mapped[str] = mapped_column(String(40), default="")
    counted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    closed_by: Mapped[str] = mapped_column(String(40), default="")
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    user: Mapped[str] = mapped_column(String(40), default="")              # sayan
    blind: Mapped[bool] = mapped_column(Boolean, default=True)
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)


class StockCountLine(Base):
    """status: OK (no difference) · POSTED (small difference, applied) · PENDING (awaiting approval) · APPROVED (approved,
    applied) · REJECTED (rejected, not applied) · STALE (stock changed after the count; must be recounted)."""
    __tablename__ = "stock_count_line"
    id: Mapped[int] = mapped_column(primary_key=True)
    count_id: Mapped[int] = mapped_column(ForeignKey("stock_count.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    batch: Mapped[str] = mapped_column(String(40), default="")
    is_new: Mapped[bool] = mapped_column(Boolean, default=False)          # found product not in the system
    system_qty: Mapped[float] = mapped_column(Float, default=0)           # at the time of counting (lot)
    loc_total: Mapped[float] = mapped_column(Float, default=0)            # the product's total in the location at the time of counting
    counted_qty: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(10), default="OK", index=True)
    decided_by: Mapped[str] = mapped_column(String(40), default="")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decision_note: Mapped[str] = mapped_column(String(200), default="")
    op_id: Mapped[str] = mapped_column(String(32), default="")            # the adjustment operation, if applied


class ProductBarcode(Base):
    """Supplier / maker barcode → product (one barcode to one product)."""
    __tablename__ = "product_barcode"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(80), unique=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    # an earlier stock code of the product (old labels must keep opening it); never listed or removed as a barcode
    legacy: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Reservation(Base):
    """Part reserved for a work order: does not move stock; shown separately from the available quantity, warns when
    issued to another job. status: ACIK (open) · KULLANILDI (used) · IPTAL (cancelled)."""
    __tablename__ = "reservation"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    qty: Mapped[float] = mapped_column(Float)
    work_order: Mapped[str] = mapped_column(String(40), default="")
    machine: Mapped[str] = mapped_column(String(80), default="")
    needed: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(12), default="ACIK", index=True)
    user: Mapped[str] = mapped_column(String(40), default="")
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class ProductLocation(Base):
    """The product's assigned shelf locations: the product may only be placed in these locations (putaway, move, return,
    count). If a warehouse has no assignment, the first putaway in that warehouse creates it."""
    __tablename__ = "product_location"
    __table_args__ = (UniqueConstraint("product_id", "location_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("location.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Movement(Base):
    """Main ledger. from_loc empty means received from outside, to_loc empty means issued out of the warehouse."""
    __tablename__ = "movement"
    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    type: Mapped[str] = mapped_column(String(20))
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), index=True)
    # Decimal (kg, litre…). SQLite keeps the decimal value even in the old INTEGER column without loss,
    # so no table change is needed for an existing database.
    qty: Mapped[float] = mapped_column(Float)
    from_loc_id: Mapped[int | None] = mapped_column(ForeignKey("location.id"), nullable=True, index=True)
    to_loc_id: Mapped[int | None] = mapped_column(ForeignKey("location.id"), nullable=True, index=True)
    batch: Mapped[str] = mapped_column(String(40), default="", index=True)   # lot code; "" = unlotted
    op_id: Mapped[str] = mapped_column(String(32), default="", index=True)   # movements of the same operation (cancelled together)
    ref: Mapped[str] = mapped_column(String(60), default="")
    user: Mapped[str] = mapped_column(String(40), default="")
    note: Mapped[str] = mapped_column(String(200), default="")
    receiver: Mapped[str] = mapped_column(String(60), default="")      # receiver (technician)
    work_order: Mapped[str] = mapped_column(String(40), default="")    # work order number
    order_no: Mapped[str] = mapped_column(String(30), default="", index=True)   # linked order (add stock)
    # manufacturer expiry date: entered at goods receipt (RECEIVE), carried to the lot-creating movement at putaway
    expiry: Mapped[date | None] = mapped_column(Date, nullable=True)
    machine_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    machine_line: Mapped[str | None] = mapped_column(String(60), nullable=True)
    usage_unit: Mapped[str | None] = mapped_column(String(30), nullable=True)
    cost_currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    unit_cost: Mapped[float | None] = mapped_column(Float, nullable=True)   # product price at that moment
    # immutability seal: previous movement's seal + this movement's fields (HMAC-SHA256) — see seal.py
    seal: Mapped[str] = mapped_column(String(64), default="")


class StockBalance(Base):
    """Current balance (location + product + lot). Only for speed: updated in the same transaction whenever a Movement is
    written, and can always be rebuilt / verified from the movement ledger (stock.verify_balances)."""
    __tablename__ = "stock_balance"
    location_id: Mapped[int] = mapped_column(ForeignKey("location.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"), primary_key=True, index=True)
    batch: Mapped[str] = mapped_column(String(40), primary_key=True, default="")
    qty: Mapped[float] = mapped_column(Float, default=0)


class StockRule(Base):
    """Critical level (min) and target level (max) per product + warehouse."""
    __tablename__ = "stock_rule"
    __table_args__ = (UniqueConstraint("product_id", "warehouse_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id"))
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouse.id"))
    min_qty: Mapped[float] = mapped_column(Float, default=0)
    max_qty: Mapped[float | None] = mapped_column(Float, nullable=True)


class User(Base):
    __tablename__ = "app_user"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True)
    full_name: Mapped[str] = mapped_column(String(80), default="")
    role: Mapped[str] = mapped_column(String(12), default="OPERATOR")
    password_hash: Mapped[str] = mapped_column(String(200))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    must_change: Mapped[bool] = mapped_column(Boolean, default=False)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    pages_json: Mapped[str | None] = mapped_column(Text, nullable=True)   # pages chosen by the admin (None = role default)
    web_access: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")   # may sign in to the web UI
    general_chat_seen: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class UserMessage(Base):
    __tablename__ = "user_message"
    id: Mapped[int] = mapped_column(primary_key=True)
    sender_id: Mapped[int | None] = mapped_column(ForeignKey("app_user.id", ondelete="SET NULL"), index=True)
    recipient_id: Mapped[int] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"), index=True)
    sender_name: Mapped[str] = mapped_column(String(80))
    recipient_name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(8))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    read_at: Mapped[datetime | None] = mapped_column(DateTime)
    reply_to: Mapped[int | None] = mapped_column(ForeignKey("user_message.id", ondelete="SET NULL"))


class TeamChatMessage(Base):
    __tablename__ = "team_chat_message"
    id: Mapped[int] = mapped_column(primary_key=True)
    sender_id: Mapped[int | None] = mapped_column(ForeignKey("app_user.id", ondelete="SET NULL"))
    sender_name: Mapped[str] = mapped_column(String(80))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class ChatAttachment(Base):
    __tablename__ = "chat_attachment"
    __table_args__ = (CheckConstraint("(private_id IS NULL) <> (general_id IS NULL)"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    private_id: Mapped[int | None] = mapped_column(ForeignKey("user_message.id", ondelete="CASCADE"), unique=True)
    general_id: Mapped[int | None] = mapped_column(ForeignKey("team_chat_message.id", ondelete="CASCADE"), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    media_type: Mapped[str] = mapped_column(String(40))
    size: Mapped[int] = mapped_column(Integer)
    data: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)


class TeamChatEntry(Base):
    __tablename__ = "team_chat_entry"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(8), index=True)
    body: Mapped[str] = mapped_column(Text)
    author_name: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_by: Mapped[str | None] = mapped_column(String(80))


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    username: Mapped[str] = mapped_column(String(40), default="")
    action: Mapped[str] = mapped_column(String(40))
    detail: Mapped[str] = mapped_column(String(300), default="")
    # immutability seal (same method as the movement ledger, separate chain) — see seal.py
    seal: Mapped[str] = mapped_column(String(64), default="")


class FieldOperationReceipt(Base):
    """The response committed with a web stock operation, for a retry after a connection loss."""
    __tablename__ = "field_operation_receipt"
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    payload_hash: Mapped[str] = mapped_column(String(64))
    result_json: Mapped[str] = mapped_column(Text)


class UserSession(Base):
    """A signed-in session (desktop window or web browser): non-administrators may have one alive at a time."""
    __tablename__ = "user_session"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(60), index=True)
    platform: Mapped[str] = mapped_column(String(10))                    # desktop | web
    device: Mapped[str] = mapped_column(String(120), default="")
    ip: Mapped[str] = mapped_column(String(60), default="")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    end_reason: Mapped[str] = mapped_column(String(80), default="")


class WebAccessLog(Base):
    """Web UI access log: sign-ins (also failed ones), operations, errors — who, from which IP / device, result.
    Page files (js / css / icons) are not logged. Kept for web_log.RETENTION_DAYS days."""
    __tablename__ = "web_access_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    username: Mapped[str] = mapped_column(String(40), default="", index=True)
    ip: Mapped[str] = mapped_column(String(45), default="")
    device: Mapped[str] = mapped_column(String(60), default="")       # e.g. "Android · Chrome"
    method: Mapped[str] = mapped_column(String(8), default="")
    path: Mapped[str] = mapped_column(String(80), default="")
    action: Mapped[str] = mapped_column(String(40), default="")       # e.g. LOGIN, LOGIN_FAILED, OP_TRANSFER
    status: Mapped[int] = mapped_column(Integer, default=0)
    ms: Mapped[int] = mapped_column(Integer, default=0)
    detail: Mapped[str] = mapped_column(String(200), default="")


class LabelJob(Base):
    """Label print history: a torn / lost label can be reprinted with the same content."""
    __tablename__ = "label_job"
    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    username: Mapped[str] = mapped_column(String(40), default="")
    template: Mapped[str] = mapped_column(String(80), default="")
    output: Mapped[str] = mapped_column(String(20), default="")       # PRINT / ZPL / PDF
    count: Mapped[int] = mapped_column(Integer, default=0)
    summary: Mapped[str] = mapped_column(String(300), default="")
    items_json: Mapped[str] = mapped_column(Text, default="[]")


class Equipment(Base):
    """Equipment register — information only, never stock: tools, measuring instruments, trucks… what we have, who has
    it, where it is used, its label code, dates and calibration. Names come from shared lists (services/picklists)."""
    __tablename__ = "equipment"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)              # the code on its label (scanned)
    name: Mapped[str] = mapped_column(String(80))
    type: Mapped[str] = mapped_column(String(60), default="", server_default="")      # list: equipment types
    brand: Mapped[str] = mapped_column(String(60), default="", server_default="")     # list: brands
    model: Mapped[str] = mapped_column(String(80), default="", server_default="")
    serial: Mapped[str] = mapped_column(String(60), default="", server_default="")
    qty: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    person: Mapped[str] = mapped_column(String(80), default="", server_default="")    # who has it (list: people + users)
    place: Mapped[str] = mapped_column(String(80), default="", server_default="")     # where it is used (list: places)
    status: Mapped[str] = mapped_column(String(12), default="KULLANIMDA", server_default="KULLANIMDA")
    acquired: Mapped[date | None] = mapped_column(Date, nullable=True)                 # bought / handed over
    cal_last: Mapped[date | None] = mapped_column(Date, nullable=True)                 # last calibration
    cal_next: Mapped[date | None] = mapped_column(Date, nullable=True)                 # next calibration (notified)
    cal_cert: Mapped[str] = mapped_column(String(60), default="", server_default="")  # calibration certificate no
    photos_json: Mapped[str] = mapped_column(Text, default="[]", server_default="[]")  # file names (data folder/foto)
    note: Mapped[str] = mapped_column(String(200), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    @property
    def photos(self) -> list[str]:
        return json.loads(self.photos_json or "[]")

    @photos.setter
    def photos(self, value: list[str]):
        self.photos_json = json.dumps(list(value or []), ensure_ascii=False)


class EquipmentLog(Base):
    """History of an equipment record: who changed what, from what to what."""
    __tablename__ = "equipment_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    user: Mapped[str] = mapped_column(String(40), default="")
    field: Mapped[str] = mapped_column(String(20))                    # new | person | place | status | cal_next | …
    old: Mapped[str] = mapped_column(String(120), default="")
    new: Mapped[str] = mapped_column(String(120), default="")


class Setting(Base):
    __tablename__ = "setting"
    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")      # label templates are stored here as JSON


from .seal import install as _seal_install  # noqa: E402

_seal_install(Movement)
_seal_install(AuditLog)
