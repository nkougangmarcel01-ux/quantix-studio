# -*- coding: utf-8 -*-
r"""
schemas_v6.py — regenere les schemas animes aux durees exactes de l'episode v6.

Les durees ne sont pas ecrites ici : elles sont lues dans l'episode, lui-meme
cale sur la voix. Impossible de desynchroniser les deux.
"""

import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)

import schemas_iss as S
from episodes import ep_002_iss as ep

DUREE_TROU = round(ep.BLOC_DUREE[3] - ep.B3_AVANT, 3)
DUREE_RUSTINES = round(ep.BLOC_DUREE[4], 3)
DUREE_POINTE = round(ep.BLOC_DUREE[5], 3)

print("schema_trou      %.2f s" % DUREE_TROU)
print("schema_rustines  %.2f s  (ruban %.2f, epoxy %.2f)"
      % (DUREE_RUSTINES, ep.T_RUBAN_REL, ep.T_EPOXY_REL))
print("schema_pointe    %.2f s" % DUREE_POINTE)

S.DUREE_TROU = DUREE_TROU
S.DUREE_RUSTINES = DUREE_RUSTINES
S.DUREE_POINTE = DUREE_POINTE
S.T_RUBAN = ep.T_RUBAN_REL
S.T_EPOXY = ep.T_EPOXY_REL

S.rendre("schema_trou", DUREE_TROU, S.image_trou)
S.rendre("schema_rustines", DUREE_RUSTINES, S.image_rustines)
S.rendre("schema_pointe", DUREE_POINTE, S.image_pointe)
S.apercus()
print("termine")
