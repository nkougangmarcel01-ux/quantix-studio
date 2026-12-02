# -*- coding: utf-8 -*-
r"""
scene_porte.py — construit la scène 3D du test « comment une porte d'avion
devient un bouchon », puis rend soit une image de contrôle, soit l'animation.

Utilisation (une fois Blender installé) :
    blender -b -P scene_porte.py -- --image      # 1 image de contrôle
    blender -b -P scene_porte.py -- --apercu     # animation en demi-résolution
    blender -b -P scene_porte.py -- --final      # animation 1080x1920

Principes de qualité appliqués (ce qui manquait aux rendus précédents) :
  1. un chanfrein sur chaque arête — sans lui, l'arête « coupe » la lumière ;
  2. des matières physiques (métal, verre, caoutchouc) au lieu de couleurs plates ;
  3. un éclairage à trois sources : principale douce, contre-jour froid, HDRI ;
  4. l'occlusion ambiante, qui assombrit les recoins et « pose » les objets ;
  5. un sol d'ombre de contact, pour que rien ne flotte ;
  6. des courbes d'animation en bézier, jamais linéaires.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

# ---------------------------------------------------------------------------
# Réglages généraux
# ---------------------------------------------------------------------------

LARGEUR_FINAL = 1080
HAUTEUR_FINAL = 1920
IMAGES_PAR_SECONDE = 60
DUREE_SECONDES = 10
IMAGES_TOTALES = IMAGES_PAR_SECONDE * DUREE_SECONDES

RACINE = r"C:\Users\L15\Studio"
SORTIE = os.path.join(RACINE, "06-travail", "blender_porte")
HDRI = os.path.join(RACINE, "05-outils", "bibliotheques", "hdri",
                    "studio_small_09_2k.hdr")


def arguments():
    """Récupère les options passées après le '--' de Blender."""
    if "--" in sys.argv:
        return sys.argv[sys.argv.index("--") + 1:]
    return ["--image"]


# ---------------------------------------------------------------------------
# Nettoyage
# ---------------------------------------------------------------------------

def vider_scene():
    """Supprime objets, matières et maillages de la scène de démarrage.
    On repart d'un fichier neutre pour que le rendu soit reproductible."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for bloc in (bpy.data.materials, bpy.data.meshes, bpy.data.lights,
                 bpy.data.cameras):
        for element in list(bloc):
            if element.users == 0:
                bloc.remove(element)


# ---------------------------------------------------------------------------
# Matières
# ---------------------------------------------------------------------------

def matiere(nom, couleur, metal=0.0, rugosite=0.5, transmission=0.0):
    """Crée une matière « Principled » : le modèle physique standard.

    metal     : 0 = plastique/peinture, 1 = métal pur.
    rugosite  : 0 = miroir, 1 = mat total. 0.45 donne un métal brossé.
    transmission : transparence optique (verre).
    """
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*couleur, 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rugosite
    if transmission:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = 1.45
    return m


def assigner(objet, matiere_obj):
    objet.data.materials.clear()
    objet.data.materials.append(matiere_obj)


# ---------------------------------------------------------------------------
# Géométrie
# ---------------------------------------------------------------------------

def chanfreiner(objet, largeur=0.015, segments=3):
    """Ajoute un chanfrein : c'est LA raison pour laquelle un rendu paraît
    réel ou faux. Une arête vive n'existe dans aucun objet fabriqué."""
    mod = objet.modifiers.new("Chanfrein", "BEVEL")
    mod.width = largeur
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(40)
    mod.harden_normals = True


def lisser(objet):
    """Normales lissées : sans ça, les facettes restent visibles."""
    bpy.context.view_layer.objects.active = objet
    objet.select_set(True)
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception:
        bpy.ops.object.shade_smooth()


def fuselage():
    """Section de fuselage en coupe : un tube horizontal dont on retire le
    quart avant, pour voir l'intérieur. C'est la « maison de poupée »
    de @youbuiltit appliquée à un avion."""
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=72, radius=1.35, depth=7.0,
        location=(0, 0, 1.35), rotation=(math.radians(90), 0, 0),
        end_fill_type="NOTHING")
    tube = bpy.context.object
    tube.name = "Fuselage"

    # Épaisseur de paroi : sans cela, la coque est une feuille sans matière.
    epaisseur = tube.modifiers.new("Paroi", "SOLIDIFY")
    epaisseur.thickness = 0.06
    epaisseur.offset = 0

    # Découpe : un cube vient retirer la partie avant-gauche du tube.
    bpy.ops.mesh.primitive_cube_add(size=6, location=(-1.9, -1.9, 2.4))
    couteau = bpy.context.object
    couteau.name = "Decoupe"
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    decoupe = tube.modifiers.new("Coupe", "BOOLEAN")
    decoupe.operation = "DIFFERENCE"
    decoupe.object = couteau
    decoupe.solver = "EXACT"
    couteau.hide_render = True
    couteau.hide_viewport = True

    chanfreiner(tube, largeur=0.012, segments=3)
    lisser(tube)
    assigner(tube, MATIERE_COQUE)
    return tube


def porte():
    """La porte-bouchon : un panneau bombé, plus large que son ouverture.
    Elle porte un hublot pour que l'œil identifie immédiatement un avion."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.0, -1.45, 1.55))
    panneau = bpy.context.object
    panneau.name = "Porte"
    panneau.scale = (0.62, 0.075, 0.95)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    chanfreiner(panneau, largeur=0.03, segments=4)
    lisser(panneau)
    assigner(panneau, MATIERE_COQUE)
    return panneau


def hublot(parent):
    """Hublot : anneau de métal + disque de verre. Le verre reflète l'HDRI,
    ce qui suffit à rendre la scène crédible."""
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48, radius=0.17, depth=0.09,
        location=(0.0, -1.53, 1.72), rotation=(math.radians(90), 0, 0))
    verre = bpy.context.object
    verre.name = "Hublot"
    assigner(verre, MATIERE_VERRE)
    lisser(verre)
    verre.parent = parent
    return verre


def fleches_pression(nombre=6):
    """Flèches de pression : de petits cônes orientés vers la porte.
    Elles matérialisent les 9 tonnes, sans texte — l'image doit parler seule."""
    fleches = []
    for i in range(nombre):
        angle = (i / nombre) * 2 * math.pi
        x = 0.42 * math.cos(angle)
        z = 1.55 + 0.55 * math.sin(angle)
        bpy.ops.mesh.primitive_cone_add(
            vertices=24, radius1=0.055, radius2=0.0, depth=0.30,
            location=(x, -0.85, z), rotation=(math.radians(-90), 0, 0))
        f = bpy.context.object
        f.name = "Pression_%d" % i
        lisser(f)
        assigner(f, MATIERE_ACCENT)
        fleches.append(f)
    return fleches


def sol():
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    plan = bpy.context.object
    plan.name = "Sol"
    assigner(plan, MATIERE_SOL)
    return plan


# ---------------------------------------------------------------------------
# Éclairage
# ---------------------------------------------------------------------------

def monde():
    """L'HDRI est la photo à 360° utilisée comme source de lumière.
    Sans lui, les métaux n'ont rien à refléter et paraissent en plastique."""
    monde = bpy.data.worlds.new("Monde")
    bpy.context.scene.world = monde
    monde.use_nodes = True
    noeuds = monde.node_tree.nodes
    liens = monde.node_tree.links
    fond = noeuds["Background"]

    if os.path.exists(HDRI):
        texture = noeuds.new("ShaderNodeTexEnvironment")
        texture.image = bpy.data.images.load(HDRI)
        liens.new(texture.outputs["Color"], fond.inputs["Color"])
        fond.inputs["Strength"].default_value = 1.0
    else:
        # Repli : ciel dégradé, moins beau mais jamais noir.
        fond.inputs["Color"].default_value = (0.05, 0.07, 0.10, 1.0)
        fond.inputs["Strength"].default_value = 0.9


def lumiere_principale():
    bpy.ops.object.light_add(type="AREA", location=(3.2, -4.0, 5.2))
    lampe = bpy.context.object
    lampe.name = "Cle"
    lampe.data.shape = "RECTANGLE"
    lampe.data.size = 5.0
    lampe.data.size_y = 3.5
    lampe.data.energy = 900
    lampe.data.color = (1.0, 0.94, 0.86)   # chaud
    lampe.rotation_euler = (math.radians(48), 0, math.radians(38))
    return lampe


def lumiere_contre():
    bpy.ops.object.light_add(type="AREA", location=(-3.5, 2.8, 3.4))
    lampe = bpy.context.object
    lampe.name = "Contre"
    lampe.data.size = 4.0
    lampe.data.energy = 420
    lampe.data.color = (0.62, 0.78, 1.0)   # froid, détache la silhouette
    lampe.rotation_euler = (math.radians(70), 0, math.radians(-135))
    return lampe


def camera():
    bpy.ops.object.camera_add(location=(5.6, -6.2, 4.9))
    cam = bpy.context.object
    cam.name = "Camera"
    cam.data.lens = 58
    cible = bpy.data.objects.new("Cible", None)
    bpy.context.collection.objects.link(cible)
    cible.location = (0, 0, 1.55)
    contrainte = cam.constraints.new("TRACK_TO")
    contrainte.target = cible
    contrainte.track_axis = "TRACK_NEGATIVE_Z"
    contrainte.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    return cam


# ---------------------------------------------------------------------------
# Animation
# ---------------------------------------------------------------------------

def animer(panneau, fleches):
    """Mouvement en trois temps, courbes bézier :
       0 - 2 s   rien ne bouge (on lit l'image)
       2 - 5 s   la porte recule puis se plaque (le « bouchon »)
       5 - 8 s   les flèches apparaissent et poussent
       8 - 10 s  plan tenu
    """
    depart = 0
    panneau.location = (0.0, -1.45, 1.55)
    panneau.keyframe_insert("location", frame=depart + 120)

    # Recul : la porte s'enfonce de 4 cm vers l'intérieur.
    panneau.location = (0.0, -1.41, 1.55)
    panneau.keyframe_insert("location", frame=depart + 195)

    # Plaquage : elle sort et s'écrase contre le cadre.
    panneau.location = (0.0, -1.50, 1.55)
    panneau.keyframe_insert("location", frame=depart + 300)
    panneau.keyframe_insert("location", frame=IMAGES_TOTALES)

    for f in fleches:
        f.scale = (0.0, 0.0, 0.0)
        f.keyframe_insert("scale", frame=depart + 300)
        f.scale = (1.0, 1.0, 1.0)
        f.keyframe_insert("scale", frame=depart + 360)

    # Bézier partout : une animation linéaire donne un mouvement mécanique.
    for objet in [panneau] + fleches:
        if not objet.animation_data or not objet.animation_data.action:
            continue
        for courbe in objet.animation_data.action.fcurves:
            for point in courbe.keyframe_points:
                point.interpolation = "BEZIER"
                point.handle_left_type = "AUTO_CLAMPED"
                point.handle_right_type = "AUTO_CLAMPED"


# ---------------------------------------------------------------------------
# Rendu
# ---------------------------------------------------------------------------

def configurer_moteur(apercu):
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"

    eevee = scene.eevee
    # Échantillons : 64 est propre, 32 suffit pour un aperçu.
    eevee.taa_render_samples = 32 if apercu else 64
    for attribut, valeur in (
            ("use_raytracing", True),        # reflets et occlusion calculés
            ("use_shadows", True),
            ("use_bloom", True),
            ("use_gtao", True),              # anciennes versions
            ("use_ssr", True)):
        if hasattr(eevee, attribut):
            setattr(eevee, attribut, valeur)

    scene.render.fps = IMAGES_PAR_SECONDE
    scene.render.resolution_x = LARGEUR_FINAL // (2 if apercu else 1)
    scene.render.resolution_y = HAUTEUR_FINAL // (2 if apercu else 1)
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"   # rendu filmique, pas cramé
    scene.view_settings.look = "AgX - Medium High Contrast"


def main():
    options = arguments()
    apercu = "--apercu" in options
    image_seule = "--image" in options

    os.makedirs(SORTIE, exist_ok=True)
    vider_scene()

    global MATIERE_COQUE, MATIERE_VERRE, MATIERE_SOL, MATIERE_ACCENT
    MATIERE_COQUE = matiere("Coque", (0.82, 0.84, 0.87), metal=0.35, rugosite=0.42)
    MATIERE_VERRE = matiere("Verre", (0.85, 0.92, 1.0), metal=0.0,
                            rugosite=0.03, transmission=0.95)
    MATIERE_SOL = matiere("Sol", (0.16, 0.17, 0.19), metal=0.0, rugosite=0.85)
    MATIERE_ACCENT = matiere("Accent", (1.0, 0.42, 0.18), metal=0.0, rugosite=0.35)

    fus = fuselage()
    pan = porte()
    hublot(pan)
    fleches = fleches_pression()
    sol()
    monde()
    lumiere_principale()
    lumiere_contre()
    camera()

    configurer_moteur(apercu)
    animer(pan, fleches)

    if image_seule:
        bpy.context.scene.frame_set(330)
        bpy.context.scene.render.filepath = os.path.join(SORTIE, "controle.png")
        bpy.ops.render.render(write_still=True)
        print("IMAGE : %s" % bpy.context.scene.render.filepath)
    else:
        bpy.context.scene.render.filepath = os.path.join(SORTIE, "porte_")
        bpy.context.scene.frame_start = 1
        bpy.context.scene.frame_end = IMAGES_TOTALES
        # Fichiers PNG : si le rendu est interrompu, on ne perd pas tout.
        bpy.context.scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(animation=True)
        print("ANIMATION : %s" % SORTIE)


if __name__ == "__main__":
    main()
