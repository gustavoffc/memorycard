import sys

if sys.version_info < (3, 12):
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, "MemoryCard needs Python 3.12 or newer. This computer opened it with Python %d.%d.\n\n"
                                     "MemoryCard necesita Python 3.12 o posterior. Esta computadora lo abrió con Python %d.%d.\n\n"
                                     "https://www.python.org/downloads/windows/" % (sys.version_info[:2] * 2), "MemoryCard", 0x30)
    sys.exit()

from memcard import actualizar

if actualizar.terminar():
    actualizar.abrir_de_nuevo(*sys.argv[1:])
    sys.exit()

from memcard.principal import main

main()
