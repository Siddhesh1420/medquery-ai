from langchain_core.documents import Document
import sys
import os
import pytest
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from corrective import route, refine_chunk


def test_route_high_score_is_correct():
    assert route({"top_score": 5.0}) == "correct"


def test_route_middle_score_is_ambiguous():
    assert route({"top_score": -2.0}) == "ambiguous"


def test_route_low_score_is_incorrect():
    assert route({"top_score": -8.0}) == "incorrect"


def test_route_no_chunks_is_incorrect():
    assert route({"top_score": None}) == "incorrect"


def test_refine_leaves_table_chunk_alone():
    # one table cell per line, like the lab report PDF
    text = "Hemoglobin\n13.1\ng/dL\n13.0 - 17.0\nNormal\nPlatelet Count\n158\nNormal"
    doc = Document(page_content=text, metadata={})
    out = refine_chunk("What is the hemoglobin value?", doc)
    assert out.page_content == text


def test_refine_keeps_the_relevant_sentence():
    text = (
        "Severe raised blood pressure is defined as systolic blood pressure of 160 mmHg or higher.\n"
        "The laboratory is open from Monday to Friday during working hours.\n"
        "The cafeteria serves lunch between noon and two in the afternoon.\n"
        "Parking is available for visitors behind the main building.\n"
        "The annual staff meeting takes place in the spring each year.\n"
        "New employees must complete a safety training course on arrival.\n"
        "The library has a quiet reading room on the second floor."
    )
    doc = Document(page_content=text, metadata={})
    out = refine_chunk("How is severe raised blood pressure defined?", doc)
    assert "160 mmHg" in out.page_content