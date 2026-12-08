import io

import pytest
from PIL import Image

from app.api2.pretraitement import PAGES_PDF_MAX, ImageInvalide, charger_pages
from tests.api2.test_routes import _faux_passeport, _police, _tesseract_present


def _pdf(*images: Image.Image) -> bytes:
    tampon = io.BytesIO()
    images[0].save(tampon, format="PDF", save_all=True, append_images=list(images[1:]))
    return tampon.getvalue()


def _page(couleur: str = "white") -> Image.Image:
    return Image.new("RGB", (800, 1100), couleur)


def test_une_image_donne_une_page():
    assert len(charger_pages(_faux_passeport())) == 1


def test_un_pdf_donne_une_image_par_page():
    pages = charger_pages(_pdf(_page(), _page("gray")))
    assert len(pages) == 2
    assert all(page.ndim == 2 and page.shape[1] == 1600 for page in pages)


def test_refuse_un_pdf_trop_long():
    with pytest.raises(ImageInvalide):
        charger_pages(_pdf(*[_page() for _ in range(PAGES_PDF_MAX + 1)]))


def test_refuse_un_pdf_abime():
    with pytest.raises(ImageInvalide):
        charger_pages(b"%PDF-1.4\nce n'est pas un vrai pdf")


@pytest.mark.skipif(not _tesseract_present() or _police() is None, reason="Tesseract ou police absents")
def test_lit_un_passeport_envoye_en_pdf():
    from app.api2.extraction import extraire

    passeport = Image.open(io.BytesIO(_faux_passeport())).convert("RGB")
    resultat = extraire(_pdf(passeport))
    assert resultat.mrz_valide is True
    assert resultat.champs.numero.valeur == "L898902C3"
