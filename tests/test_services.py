 
import io

from types import SimpleNamespace

import pytest

from docx import Document

from openpyxl import Workbook

from pypdf import PdfWriter

from app.services.chunker import split_text

from app.services.document_processor import extract_text

from app.services import ingestion, vector_store

class FakeQdrant:

    def __init__(self):

        self.created = False

        self.points = []

    def collection_exists(self, name):

        return self.created

    def create_collection(self, **kwargs):

        self.created = True

    def upsert(self, **kwargs):

        self.points.extend(kwargs["points"])

    def query_points(self, **kwargs):

        return SimpleNamespace(points=[])

def test_split_text():

    chunks = split_text("A " * 1200, chunk_size=500, overlap=50)

    assert len(chunks) > 1

    assert all(chunks)

def test_split_empty_text():

    assert split_text("") == []

def test_extract_txt():

    result = extract_text("hello world.txt", b"Hello world")

    assert "Hello world" in result

def test_extract_csv():

    result = extract_text("data.csv", b"name,age\nJohn,25")

    assert "John" in result

def test_extract_html():

    result = extract_text("page.html", b"<html><body>Hello</body></html>")

    assert "Hello" in result

def test_extract_docx():

    document = Document()

    document.add_paragraph("Document test")

    buffer = io.BytesIO()

    document.save(buffer)

    result = extract_text("test.docx", buffer.getvalue())

    assert "Document test" in result

def test_extract_xlsx():

    workbook = Workbook()

    sheet = workbook.active

    sheet["A1"] = "Spreadsheet test"

    buffer = io.BytesIO()

    workbook.save(buffer)

    result = extract_text("test.xlsx", buffer.getvalue())

    assert "Spreadsheet test" in result

def test_extract_pdf():

    writer = PdfWriter()

    writer.add_blank_page(width=72, height=72)

    buffer = io.BytesIO()

    writer.write(buffer)

    result = extract_text("test.pdf", buffer.getvalue())

    assert isinstance(result, str)

def test_unsupported_file():

    with pytest.raises(ValueError):

        extract_text("test.exe", b"data")

def test_ingestion_process(monkeypatch):

    monkeypatch.setattr(

        ingestion,

        "extract_text",

        lambda filename, content: "A sample document for testing.",

    )

    monkeypatch.setattr(

        ingestion,

        "split_text",

        lambda text: ["A sample document for testing."],

    )

    monkeypatch.setattr(

        ingestion,

        "index_chunks",

        lambda tenant_id, document_id, chunks: 1,

    )

    result = ingestion.process_document(

        "tenant-1",

        "document-1",

        "test.txt",

        b"sample",

    )

    assert result["total_chunks"] == 1

    assert result["indexed_chunks"] == 1

def test_search_chunks(monkeypatch):

    fake = FakeQdrant()

    fake.created = True

    monkeypatch.setattr(vector_store, "client", fake)

    results = vector_store.search_chunks("tenant-1", "document search")

    assert results == []

def test_ensure_semantic_collection(monkeypatch):

    fake = FakeQdrant()

    monkeypatch.setattr(vector_store, "client", fake)

    vector_store.ensure_semantic_collection()

    assert fake.created

def test_create_semantic_vector(monkeypatch):

    class FakeVector(list):

        def tolist(self):

            return list(self)

    class FakeEmbedding:

        def embed(self, texts):

            return iter([FakeVector([0.1, 0.2, 0.3])])

    monkeypatch.setattr(

        vector_store,

        "get_embedding_model",

        lambda: FakeEmbedding(),

    )

    result = vector_store.create_semantic_vector("test document")

    assert result == [0.1, 0.2, 0.3]

def test_rerank_results(monkeypatch):

    results = [

        SimpleNamespace(id="1", payload={"text": "first document"}),

        SimpleNamespace(id="2", payload={"text": "second document"}),

    ]

    class FakeReranker:

        def predict(self, pairs):

            return [0.2, 0.9]

    monkeypatch.setattr(

        vector_store,

        "get_reranker",

        lambda: FakeReranker(),

    )

    ranked = vector_store.rerank_results("test query", results, 2)

    assert ranked[0].id == "2"

    assert ranked[1].id == "1"

def test_rerank_empty_results():

    assert vector_store.rerank_results("query", [], 5) == []

def test_search_chunks_with_keyword_search(monkeypatch):

    semantic = SimpleNamespace(

        id="doc1",

        score=0.8,

        payload={"text": "enterprise platform"},

    )

    keyword = SimpleNamespace(

        id="doc2",

        score=0.7,

        payload={"text": "document retrieval"},

    )

    irrelevant = SimpleNamespace(

        id="doc3",

        score=0.1,

        payload={"text": "unrelated information"},

    )

    class FakeSearchClient:

        def collection_exists(self, name):

            return True

        def query_points(self, **kwargs):

            return SimpleNamespace(points=[semantic])

        def scroll(self, **kwargs):

            return [semantic, keyword, irrelevant], None

    monkeypatch.setattr(vector_store, "client", FakeSearchClient())

    monkeypatch.setattr(

        vector_store,

        "create_semantic_vector",

        lambda q: [0.1],

    )

    monkeypatch.setattr(

        vector_store,

        "rerank_results",

        lambda q, results, limit: results[:limit],

    )

    results = vector_store.search_chunks("tenant-1", "document retrieval")

    assert len(results) == 2

    assert {result.id for result in results} == {"doc1", "doc2"}

