
from pathlib import Path
import re

root = Path(__file__).resolve().parent

templates = root / "templates"
src = root / "frontend" / "src"
pages = src / "pages"

pages.mkdir(parents=True, exist_ok=True)


def convert_to_jsx(content):
    content = re.sub(
        r"<!--(.*?)-->",
        r"{/*\1*/}",
        content,
        flags=re.S
    )

    attributes = {
        "class": "className",
        "for": "htmlFor",
        "autocomplete": "autoComplete",
        "tabindex": "tabIndex",
        "maxlength": "maxLength",
        "minlength": "minLength",
        "colspan": "colSpan",
        "rowspan": "rowSpan",
        "readonly": "readOnly",
        "autofocus": "autoFocus",
        "srcset": "srcSet"
    }

    for old, new in attributes.items():
        content = re.sub(
            rf"\b{old}=",
            f"{new}=",
            content
        )

    content = re.sub(
        r"<(input|br|hr|img|source|area|meta|link|wbr)\b([^>]*?)(?<!/)>",
        r"<\1\2 />",
        content,
        flags=re.I
    )

    content = re.sub(
        r"<input\b[^>]*>",
        lambda match: re.sub(
            r"\bvalue=",
            "defaultValue=",
            match.group()
        ),
        content
    )

    return content


# Memindahkan seluruh halaman dashboard

imports = []

for file in sorted((templates / "pages").glob("*.html")):

    name = file.stem.capitalize()

    content = convert_to_jsx(
        file.read_text(encoding="utf-8")
    )

    extra_import = ""

    if name == "Population":

        extra_import = (
            "import RegionalMap from "
            "'../RegionalMap.jsx';\n"
        )

        content = content.replace(
            '<div id="regionalInsights"',
            '<RegionalMap />\n'
            '<div id="regionalInsights"',
            1
        )

    component = (
        extra_import
        + f"export default function {name}() {{\n"
        + "  return (\n"
        + content
        + "\n  );\n}\n"
    )

    output = pages / f"{name}.jsx"

    output.write_text(
        component,
        encoding="utf-8"
    )

    imports.append(
        f"import {name} from './pages/{name}.jsx';"
    )

    print(f"Berhasil membuat: {name}.jsx")


# Membuat App.jsx

html = (templates / "index.html").read_text(
    encoding="utf-8"
)

body = html.split("<body>", 1)[1]
body = body.split("<script", 1)[0].strip()

body = convert_to_jsx(body)

body = re.sub(
    r'{% include "pages/(\w+)\.html" %}',
    lambda match:
        f"<{match.group(1).capitalize()} />",
    body
)

app = (
    "import { useEffect } from 'react';\n"
    "import { initializeDashboard } "
    "from './dashboardBridge.js';\n"
    + "\n".join(imports)
    + "\n\nexport default function App() {\n"
    + """
    useEffect(() => {

        initializeDashboard().catch(error => {

            const box = document.getElementById('error');

            if (box) {
                box.textContent = error.message;
                box.className = 'alert alert-danger';
            }

        });

    }, []);

    return (
    """
    + body
    + "\n    );\n}\n"
)

(src / "App.jsx").write_text(
    app,
    encoding="utf-8"
)

print("Berhasil membuat App.jsx")
print("Migrasi halaman React selesai.")
