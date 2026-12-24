"""Écrit version_info.txt : nom et version inscrits dans les propriétés du .exe."""
from version import AUTEUR, VERSION

PRODUIT = "k1rOuX Maintenance Tool"

nombres = tuple((list(map(int, VERSION.split("."))) + [0, 0, 0, 0])[:4])
textes = {
    "CompanyName": AUTEUR,
    "FileDescription": PRODUIT,
    "FileVersion": VERSION,
    "InternalName": "k1rOuX_Maintenance_Tool",
    "LegalCopyright": f"© 2026 {AUTEUR} — GNU GPL v3",
    "OriginalFilename": f"k1rOuX_Maintenance_Tool_v{VERSION}.exe",
    "ProductName": PRODUIT,
    "ProductVersion": VERSION,
}
chaines = ", ".join(f"StringStruct({cle!r}, {valeur!r})" for cle, valeur in textes.items())

with open("version_info.txt", "w", encoding="utf-8") as fichier:
    fichier.write(
        f"VSVersionInfo(ffi=FixedFileInfo(filevers={nombres}, prodvers={nombres}),\n"
        f"  kids=[StringFileInfo([StringTable('040904B0', [{chaines}])]),\n"
        f"        VarFileInfo([VarStruct('Translation', [1033, 1200])])])\n")
