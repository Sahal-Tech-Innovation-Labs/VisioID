import io

import cv2
import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageOps, UnidentifiedImageError

TAILLE_MAX = 10 * 1024 * 1024
PIXELS_MAX = 40_000_000
FORMATS_ACCEPTES = {"JPEG", "PNG"}
LARGEUR_CIBLE = 1600
# PDF : une pièce tient sur 2 pages au plus (recto et verso). Au-delà, on refuse.
PAGES_PDF_MAX = 2


class ImageInvalide(ValueError):
    pass


def charger_pages(contenu: bytes) -> list[np.ndarray]:
    """Accepte une image (JPEG, PNG) ou un PDF. Renvoie une image en niveaux de gris par page."""
    if contenu[:5] == b"%PDF-":
        return _pages_pdf(contenu)
    return [charger_image(contenu)]


def _pages_pdf(contenu: bytes) -> list[np.ndarray]:
    """
    Transforme les pages d'un PDF en images. Le PDF n'est jamais « ouvert » comme un document actif :
    on ne fait que dessiner chaque page, et on limite le nombre de pages et la taille des images.
    """
    if len(contenu) > TAILLE_MAX:
        raise ImageInvalide("Fichier trop lourd (10 Mo maximum).")
    try:
        document = pdfium.PdfDocument(contenu)
    except Exception as erreur:  # PDF abîmé, chiffré, mot de passe...
        raise ImageInvalide("Le PDF n'a pas pu être lu.") from erreur

    try:
        if len(document) == 0:
            raise ImageInvalide("Le PDF est vide.")
        if len(document) > PAGES_PDF_MAX:
            raise ImageInvalide(f"PDF trop long : {PAGES_PDF_MAX} pages maximum.")
        pages = []
        for index in range(len(document)):
            page = document[index]
            largeur_pt, hauteur_pt = page.get_size()
            if largeur_pt <= 0 or hauteur_pt <= 0:
                raise ImageInvalide("Le PDF n'a pas pu être lu.")
            echelle = LARGEUR_CIBLE / largeur_pt
            if LARGEUR_CIBLE * hauteur_pt * echelle > PIXELS_MAX:
                raise ImageInvalide("Page de PDF trop grande.")
            gris = page.render(scale=echelle, grayscale=True).to_numpy()
            if gris.ndim == 3:
                gris = gris[:, :, 0]
            pages.append(_redimensionner(gris))
        return pages
    except ImageInvalide:
        raise
    except Exception as erreur:
        raise ImageInvalide("Le PDF n'a pas pu être lu.") from erreur
    finally:
        document.close()


def charger_image(contenu: bytes) -> np.ndarray:
    """Vérifie que les octets sont une vraie image et la renvoie en niveaux de gris, bien orientée."""
    if len(contenu) > TAILLE_MAX:
        raise ImageInvalide("Image trop lourde (10 Mo maximum).")
    try:
        with Image.open(io.BytesIO(contenu)) as image:
            if image.format not in FORMATS_ACCEPTES:
                raise ImageInvalide("Format non accepté. Envoyez une photo JPEG ou PNG, ou un PDF.")
            if image.width * image.height > PIXELS_MAX:
                raise ImageInvalide("Image trop grande.")
            gris = ImageOps.exif_transpose(image).convert("L")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as erreur:
        raise ImageInvalide("Le fichier n'est pas une image valide.") from erreur
    return _redimensionner(np.array(gris))


def _redimensionner(gris: np.ndarray) -> np.ndarray:
    hauteur, largeur = gris.shape
    if largeur == LARGEUR_CIBLE:
        return gris
    echelle = LARGEUR_CIBLE / largeur
    interpolation = cv2.INTER_CUBIC if echelle > 1 else cv2.INTER_AREA
    return cv2.resize(gris, (LARGEUR_CIBLE, int(hauteur * echelle)), interpolation=interpolation)


def preparer_pour_ocr(gris: np.ndarray) -> np.ndarray:
    """Améliore le contraste local : utile pour les photos prises au téléphone, souvent mal éclairées."""
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gris)


def binariser(gris: np.ndarray) -> np.ndarray:
    flou = cv2.GaussianBlur(gris, (3, 3), 0)
    _, noir_et_blanc = cv2.threshold(flou, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    return noir_et_blanc


def zones_mrz(gris: np.ndarray) -> list[np.ndarray]:
    """
    Renvoie les zones où la MRZ a le plus de chances de se trouver, de la plus probable à la moins probable :
    les bandes de texte larges et serrées détectées dans l'image, puis le bas du document, puis l'image entière.
    """
    hauteur, largeur = gris.shape
    zones = []

    noyau_ligne = cv2.getStructuringElement(cv2.MORPH_RECT, (13, 5))
    noyau_bloc = cv2.getStructuringElement(cv2.MORPH_RECT, (21, 21))

    flou = cv2.GaussianBlur(gris, (3, 3), 0)
    blackhat = cv2.morphologyEx(flou, cv2.MORPH_BLACKHAT, noyau_ligne)
    gradient = np.absolute(cv2.Sobel(blackhat, cv2.CV_32F, 1, 0, ksize=-1))
    etendue = gradient.max() - gradient.min()
    gradient = (255 * (gradient - gradient.min()) / (etendue or 1)).astype("uint8")
    gradient = cv2.morphologyEx(gradient, cv2.MORPH_CLOSE, noyau_ligne)
    _, masque = cv2.threshold(gradient, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    masque = cv2.morphologyEx(masque, cv2.MORPH_CLOSE, noyau_bloc)
    masque = cv2.erode(masque, None, iterations=4)

    contours, _ = cv2.findContours(masque, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:5]:
        x, y, l, h = cv2.boundingRect(contour)
        if l / largeur > 0.6 and l / max(h, 1) > 4:
            marge_x, marge_y = int(l * 0.03), int(h * 0.25)
            zones.append(gris[
                max(0, y - marge_y):min(hauteur, y + h + marge_y),
                max(0, x - marge_x):min(largeur, x + l + marge_x),
            ])

    zones.append(gris[int(hauteur * 0.65):, :])
    zones.append(gris)
    return zones
