# Third-party notices

This file records third-party software and assets referenced by this project. It is not a grant of rights in those materials. Refer to each upstream license for its full terms. Versions below are the versions pinned by the project manifests or the external URL used by the frontend.

## Externally referenced frontend assets

These assets are loaded from third-party CDNs at runtime. Their library files are not included in this repository.

### Font Awesome Free 6.4.0

`templates/base.html` references Font Awesome Free 6.4.0 from cdnjs. The UI uses Free icons through Font Awesome CSS classes. Font Awesome Free identifies these licenses by asset type: icons use CC BY 4.0, web/desktop fonts use SIL Open Font License 1.1, and non-font/non-icon code uses MIT. The CDN reference does not include Font Awesome source files in this repository.

- Official license summary: [Font Awesome Free License](https://fontawesome.com/license/free)
- CC BY 4.0: [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- SIL OFL 1.1: [Open Font License](https://openfontlicense.org/open-font-license-official-text/)
- MIT: [MIT License](https://opensource.org/license/mit/)
- Referenced stylesheet: `https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css`

### Google Fonts

`templates/base.html` references these families from Google Fonts: **Inter** and **Playfair Display**. The project does not bundle font files. The upstream Google Fonts family directories provide OFL license files for both families.

- Inter: [Google Fonts family](https://fonts.google.com/specimen/Inter) · [upstream OFL file](https://github.com/google/fonts/blob/main/ofl/inter/OFL.txt)
- Playfair Display: [Google Fonts family](https://fonts.google.com/specimen/Playfair+Display) · [upstream OFL file](https://github.com/google/fonts/blob/main/ofl/playfairdisplay/OFL.txt)
- SIL OFL 1.1: [Open Font License](https://openfontlicense.org/open-font-license-official-text/)

## Direct Python dependencies

These are the direct packages named in `requirements.txt` and `requirements-training.txt`. Runtime package versions are pinned in `requirements.txt`; training and test additions are pinned in `requirements-training.txt`. License identifiers and terms were checked against the installed distribution metadata and/or upstream project license files. Transitive dependencies and any separately licensed bundled components retain their own terms and are not exhaustively listed here.

| Package | Pinned version | Manifest | License information | Official license/source |
| --- | ---: | --- | --- | --- |
| Flask | 3.1.3 | Runtime | BSD 3-Clause | [Flask license](https://github.com/pallets/flask/blob/main/LICENSE.txt) |
| Flask-SQLAlchemy | 3.1.1 | Runtime | BSD 3-Clause | [Flask-SQLAlchemy license](https://github.com/pallets-eco/flask-sqlalchemy/blob/main/LICENSE.txt) |
| Werkzeug | 3.1.9 | Runtime | BSD 3-Clause | [Werkzeug license](https://github.com/pallets/werkzeug/blob/main/LICENSE.txt) |
| Pillow | 13.0.0 | Runtime | MIT-CMU | [Pillow license](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |
| NumPy | 2.2.6 | Runtime | BSD 3-Clause | [NumPy license](https://github.com/numpy/numpy/blob/main/LICENSE.txt) |
| TensorFlow | 2.22.1 | Runtime | Apache License 2.0 | [TensorFlow license](https://github.com/tensorflow/tensorflow/blob/master/LICENSE) |
| python-dotenv | 1.2.2 | Runtime | BSD 3-Clause | [python-dotenv license](https://github.com/theskumar/python-dotenv/blob/main/LICENSE) |
| pandas | 2.3.3 | Training/reporting | BSD 3-Clause | [pandas license](https://github.com/pandas-dev/pandas/blob/main/LICENSE) |
| scikit-learn | 1.8.0 | Training/reporting | BSD 3-Clause | [scikit-learn license](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING) |
| Matplotlib | 3.10.8 | Training/reporting | Matplotlib License Agreement (PSF-based; not represented here as an SPDX identifier) | [Matplotlib license](https://github.com/matplotlib/matplotlib/blob/main/LICENSE/LICENSE) |
| seaborn | 0.13.2 | Training/reporting | BSD 3-Clause | [seaborn license](https://github.com/mwaskom/seaborn/blob/master/LICENSE.md) |
| pytest | 9.0.3 | Training/test | MIT | [pytest license](https://github.com/pytest-dev/pytest/blob/main/LICENSE) |

The application can also call the Groq chat API when configured. This repository includes client request code but does not include or grant rights to the external service; service terms apply to its use.

## Scope of the project MIT license

The root `LICENSE` applies only to original project materials owned by the project author. Third-party dependencies and externally referenced assets remain under their respective licenses. HAM10000 dataset files are not included or relicensed. Existing trained model weights are excluded and have no established redistribution permission. The project MIT license grants no rights to excluded datasets, model weights, or other third-party materials.
