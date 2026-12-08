
import csv

import io

from html.parser import HTMLParser

from pypdf import PdfReader

from docx import Document

from openpyxl import load_workbook

class TextExtractor(HTMLParser):

    def __init__(self):

        super().__init__()

        self.parts = []

        self.skip = False

    def handle_starttag(self, tag, attrs):

        if tag in ("script", "style"):

            self.skip = True

    def handle_endtag(self, tag):

        if tag in ("script", "style"):

            self.skip = False

    def handle_data(self, data):

        if not self.skip and data.strip():

            self.parts.append(data.strip())

def extract_text(filename: str, content: bytes) -> str:

    extension = filename.lower().rsplit(".", 1)[-1]

    if extension == "pdf":

        reader = PdfReader(io.BytesIO(content))

        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if extension == "docx":

        document = Document(io.BytesIO(content))

        return "\n".join(p.text for p in document.paragraphs)

    if extension == "xlsx":

        workbook = load_workbook(

            io.BytesIO(content),

            read_only=True,

            data_only=True

        )

        rows = []

        for sheet in workbook.worksheets:

            rows.append(f"Sheet: {sheet.title}")

            for row in sheet.iter_rows(values_only=True):

                rows.append(" | ".join(

                    str(value) for value in row if value is not None

                ))

        workbook.close()

        return "\n".join(rows)

    if extension == "csv":

        text = content.decode("utf-8-sig", errors="replace")

        return "\n".join(

            " | ".join(row) for row in csv.reader(io.StringIO(text))

        )

    if extension == "txt":

        return content.decode("utf-8", errors="replace")

    if extension == "html":

        parser = TextExtractor()

        parser.feed(content.decode("utf-8", errors="replace"))

        return "\n".join(parser.parts)

    raise ValueError("Unsupported document format")

