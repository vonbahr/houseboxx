"""Trafik-proxy per gata: 2 = stor utfartled/arterial, 1 = tydligt trafikerad, 0 = lugn."""
import re

TRAFIK2 = {"Valhallavägen", "Sveavägen", "Vasagatan", "Kungsgatan", "Sankt Eriksgatan"}
TRAFIK1 = {"Odengatan", "Karlavägen", "Birger Jarlsgatan", "Narvavägen", "Strandvägen",
           "Torsgatan", "Norrtullsgatan", "Döbelnsgatan", "Karlbergsvägen",
           "Regeringsgatan", "Upplandsgatan"}

def gata(addr):
    m = re.match(r"^([^\d]+?)\s*\d", addr or "")
    return m.group(1).strip() if m else (addr or "")

def trafik(addr):
    g = gata(addr)
    if g in TRAFIK2: return 2
    if g in TRAFIK1: return 1
    return 0
