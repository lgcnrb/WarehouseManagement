# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Sending raw (RAW) data to a Windows printer — for printer languages such as ZPL / TSPL. No extra package needed
(winspool.drv, ctypes). Raises DomainError outside Windows."""
import ctypes
import sys
from ctypes import wintypes

from ..errors import DomainError


class RawPrintError(DomainError):
    pass


def printers(*, unattended: bool = False) -> list[str]:
    """Installed printers (local + connected network printers), straight from Windows (EnumPrintersW, level 4)."""
    if sys.platform != "win32":
        return []

    class _Info5(ctypes.Structure):
        _fields_ = [("pPrinterName", wintypes.LPWSTR), ("pPortName", wintypes.LPWSTR), ("Attributes", wintypes.DWORD),
                    ("DeviceNotSelectedTimeout", wintypes.DWORD), ("TransmissionRetryTimeout", wintypes.DWORD)]

    ws = ctypes.WinDLL("winspool.drv", use_last_error=True)
    flags = 0x2 | 0x4                                       # PRINTER_ENUM_LOCAL | PRINTER_ENUM_CONNECTIONS
    need, count = wintypes.DWORD(), wintypes.DWORD()
    ws.EnumPrintersW(flags, None, 5, None, 0, ctypes.byref(need), ctypes.byref(count))
    if not need.value:
        return []
    buf = ctypes.create_string_buffer(need.value)
    if not ws.EnumPrintersW(flags, None, 5, buf, need, ctypes.byref(need), ctypes.byref(count)):
        return []
    items = ctypes.cast(buf, ctypes.POINTER(_Info5))
    # These ports wait for a Save As dialog on the host. Web users can download a PDF directly.
    interactive = {"file:", "portprompt:", "prompt:", "shrfax:", "nul:"}
    return [it.pPrinterName for it in items[:count.value] if it.pPrinterName and
            (not unattended or (it.pPortName or "").lower() not in interactive)]


def default_printer() -> str:
    """Windows' default printer ('' if none)."""
    if sys.platform != "win32":
        return ""
    ws = ctypes.WinDLL("winspool.drv", use_last_error=True)
    size = wintypes.DWORD(0)
    ws.GetDefaultPrinterW(None, ctypes.byref(size))
    if not size.value:
        return ""
    buf = ctypes.create_unicode_buffer(size.value)
    return buf.value if ws.GetDefaultPrinterW(buf, ctypes.byref(size)) else ""


class _DocInfo(ctypes.Structure):
    _fields_ = [("pDocName", wintypes.LPWSTR), ("pOutputFile", wintypes.LPWSTR), ("pDatatype", wintypes.LPWSTR)]


def send_raw(printer: str, data: bytes, title: str = "WMS") -> int:
    """Sends the data to the printer without going through the driver; returns the number of bytes sent."""
    if sys.platform != "win32":
        raise RawPrintError("Doğrudan yazdırma yalnız Windows'ta destekleniyor")
    if not printer:
        raise RawPrintError("Yazıcı seçilmedi")
    ws = ctypes.WinDLL("winspool.drv", use_last_error=True)
    h = wintypes.HANDLE()
    if not ws.OpenPrinterW(printer, ctypes.byref(h), None):
        raise RawPrintError(f"Yazıcı açılamadı: {printer}")
    try:
        doc = _DocInfo(title, None, "RAW")
        if not ws.StartDocPrinterW(h, 1, ctypes.byref(doc)):
            raise RawPrintError(f"Yazdırma başlatılamadı: {printer} (hata {ctypes.get_last_error()})")
        try:
            ws.StartPagePrinter(h)
            written = wintypes.DWORD()
            buf = ctypes.create_string_buffer(data, len(data))
            if not ws.WritePrinter(h, buf, len(data), ctypes.byref(written)):
                raise RawPrintError(f"Yazıcıya gönderilemedi (hata {ctypes.get_last_error()})")
            ws.EndPagePrinter(h)
        finally:
            ws.EndDocPrinter(h)
    finally:
        ws.ClosePrinter(h)
    return written.value
