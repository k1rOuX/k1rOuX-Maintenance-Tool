"""Codes d'arrêt des écrans bleus : nom officiel et piste probable."""
import re

# code : (nom, famille de la piste)
CODES = {
    0x0A: ("IRQL_NOT_LESS_OR_EQUAL", "pilote"),
    0x19: ("BAD_POOL_HEADER", "pilote"),
    0x1A: ("MEMORY_MANAGEMENT", "memoire"),
    0x24: ("NTFS_FILE_SYSTEM", "disque"),
    0x3B: ("SYSTEM_SERVICE_EXCEPTION", "pilote"),
    0x4E: ("PFN_LIST_CORRUPT", "memoire"),
    0x50: ("PAGE_FAULT_IN_NONPAGED_AREA", "memoire"),
    0x7A: ("KERNEL_DATA_INPAGE_ERROR", "disque"),
    0x7B: ("INACCESSIBLE_BOOT_DEVICE", "disque"),
    0x7E: ("SYSTEM_THREAD_EXCEPTION_NOT_HANDLED", "pilote"),
    0x9F: ("DRIVER_POWER_STATE_FAILURE", "pilote"),
    0xC2: ("BAD_POOL_CALLER", "pilote"),
    0xD1: ("DRIVER_IRQL_NOT_LESS_OR_EQUAL", "pilote"),
    0xEF: ("CRITICAL_PROCESS_DIED", "systeme"),
    0xF4: ("CRITICAL_OBJECT_TERMINATION", "systeme"),
    0x101: ("CLOCK_WATCHDOG_TIMEOUT", "materiel"),
    0x116: ("VIDEO_TDR_FAILURE", "graphique"),
    0x119: ("VIDEO_SCHEDULER_INTERNAL_ERROR", "graphique"),
    0x124: ("WHEA_UNCORRECTABLE_ERROR", "materiel"),
    0x133: ("DPC_WATCHDOG_VIOLATION", "pilote"),
    0x139: ("KERNEL_SECURITY_CHECK_FAILURE", "pilote"),
    0x154: ("UNEXPECTED_STORE_EXCEPTION", "disque"),
}


def extraire(numero, valeur):
    """Code d'arrêt d'un événement 1001 (« 0x00000116 (...) ») ou 41 (décimal), sinon None."""
    motif = r"\s*0x([0-9a-fA-F]{1,8})\b" if numero == 1001 else r"\s*(\d{1,10})\s*$"
    trouve = re.match(motif, valeur)
    if not trouve:
        return None
    return int(trouve.group(1), 16 if numero == 1001 else 10) or None


def decrire(code):
    """(texte « 0x116 VIDEO_TDR_FAILURE », clé de traduction de la piste)"""
    nom, famille = CODES.get(code, ("", "inconnu"))
    return f"0x{code:X} {nom}".strip(), "piste_" + famille
