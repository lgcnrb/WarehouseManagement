# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Page definitions shared by the desktop and web clients."""
# (key, title, icon, required permission | None = everyone, module, class)
NAV = [
    ("dashboard", "Gösterge paneli", "home", None, "dashboard", "DashboardPage"),
    ("stock", "Stok durumu", "layers", None, "stock", "StockPage"),
    ("part_quantities", "Parça stokları", "box", None, "stock", "PartQuantitiesPage"),
    # warehouse flow: order → receipt / putaway / usage → label → address transfer → reservation → count → terminal
    ("operations", "İşlemler", "repeat", "operate", "operations", "OperationsPage"),
    ("labels", "Etiketler", "tag", "labels", "labels", "LabelsPage"),
    ("addr_transfer", "Adres transferi", "truck", "operate", "address_ops", "AddressTransferPage"),
    ("area_ops", "Alana ver", "upload", "operate", "area_ops", "AreaOpsPage"),
    ("terminal", "Saha terminali", "scan", "operate", "terminal", "TerminalPage"),
    ("stock_adjust", "Sayım", "edit", "count", "counting", "CountPage"),
    ("reservations", "Rezervasyonlar", "archive", None, "reservations", "ReservationsPage"),
    ("movements", "Hareketler", "clock", None, "movements", "MovementsPage"),
    ("reports", "Raporlar", "trend", None, "reports", "ReportsPage"),
    # equipment register: information only (who has what, what is where), never stock
    ("equipment", "Ekipman", "tool", None, "equipment", "EquipmentPage"),
    ("audit_log", "Denetim kaydı", "shield", "audit", "audit_log", "AuditLogPage"),
    # definitions: the most used first
    ("products", "Ürünler", "box", None, "products", "ProductsPage"),
    ("rules", "Stok kuralları", "shield", "rules", "rules", "RulesPage"),
    ("locations", "Adresler", "pin", None, "locations", "LocationsPage"),
    ("machines", "Makineler", "activity", None, "machines", "MachinesPage"),
    ("picklists", "Listeler", "list", "catalog", "picklists", "PickListsPage"),
    ("users", "Kullanıcılar", "users", "users", "users", "UsersPage"),
    ("settings", "Ayarlar", "sliders", "settings", "settings", "SettingsPage"),
    ("web_admin", "Web sunucusu", "database", "settings", "web_admin", "WebAdminPage"),
]
# Sidebar sections (same order as NAV); the title also appears in the top bar as "Section › Page"
SECTIONS = [
    ("Genel", ["dashboard", "stock", "part_quantities"]),
    ("Depo işlemleri", ["operations", "labels", "addr_transfer", "area_ops", "terminal", "stock_adjust", "reservations"]),
    ("Kayıtlar", ["movements", "reports", "equipment", "audit_log"]),
    ("Tanımlar", ["products", "rules", "locations", "machines", "picklists"]),
    ("Sistem", ["users", "settings"]),
]
OPEN_SIDEBAR_SECTIONS = ("Genel", "Depo işlemleri")
# Pages shown inside another page instead of the sidebar when the user can open both (otherwise they stay in the
# menu): page → (host page, the host's parameters, web address). Links to them open the host.
HOSTED = {"addr_transfer": ("operations", {"op": "addr"}, "#/operations/addr"),
          "audit_log": ("users", {"tab": "audit"}, "#/users/audit"),
          "web_admin": ("settings", {"section": "web"}, "#/settings/web")}
NOT_CHOSEN = ("web_admin",)          # part of Settings: not offered on its own in a user's page choice
SECTION_OF = {k: title for title, keys in SECTIONS for k in keys} | {"web_admin": "Sistem"}

# Pages a role sees when the administrator has not chosen a user's pages (None = every page the role may open).
# Operators work on the floor: only their daily pages, the rest stays out of the way.
DEFAULT_PAGES = {"OPERATOR": ("dashboard", "stock", "part_quantities", "operations", "area_ops", "stock_adjust", "terminal")}
ALWAYS = ("dashboard",)                                   # the home page: always open (the app starts there)


def permitted(role: str) -> list[str]:
    """Pages the role is allowed to open at all (permission)."""
    from .authz import can
    return [k for k, _t, _i, perm, _m, _c in NAV if perm is None or can(role, perm)]


def hosted_for(user: dict) -> dict[str, tuple]:
    """The pages this user finds inside another page (both open for the user): page → (host, parameters, web address)."""
    mine = set(pages_for(user))
    return {k: v for k, v in HOSTED.items() if k in mine and v[0] in mine}


def pages_for(user: dict) -> list[str]:
    """The pages this user sees, in menu order: administrators everything; otherwise the administrator's choice for
    the user, or the role default — always limited to what the role may open."""
    role = user.get("role", "")
    allowed = permitted(role)
    if role == "ADMIN":
        return allowed
    chosen = user.get("pages")
    if chosen is None:
        chosen = DEFAULT_PAGES.get(role)
    if chosen is None:
        return allowed
    return [k for k in allowed if k in set(chosen) | set(ALWAYS)]
