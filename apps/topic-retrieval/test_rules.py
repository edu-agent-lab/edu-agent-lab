"""규칙으로 판단하는 부분(check_material, parse_picks) 점검. LLM·인덱스 없이 돈다.

    python test_rules.py
"""
from pathlib import Path

from generate import check_material
from search import parse_picks

SAMPLES = Path(__file__).resolve().parents[2] / "docs" / "topic-retrieval" / "samples"
PICKED = [{"code": "9사(지리)12-02"}]


def test_check_material():
    # 실제 생성 결과 4건(유형별)은 깨끗해야 한다. 활동지는 "## 1. 자료 개요"처럼 번호가 붙는다.
    samples = sorted(SAMPLES.glob("*.md"))
    assert len(samples) == 4
    for path in samples:
        assert check_material(path.read_text(encoding="utf-8"), PICKED) == [], path.name

    good = (SAMPLES / "토론자료.md").read_text(encoding="utf-8")

    # 항목이 빠지면 잡는다
    broken = good.replace("## 평가 루브릭", "## 평가")
    assert check_material(broken, PICKED) == ["빠진 항목: 평가 루브릭"]

    # 고르지 않은 코드를 인용하면 잡는다 (과목 뒤 숫자가 붙는 고등 코드 형식 포함)
    invented = good + "\n(10공수1-01-01) (9사(지리)12-03)"
    assert check_material(invented, PICKED) == [
        "고르지 않은 성취기준 코드 인용: 10공수1-01-01, 9사(지리)12-03"
    ]

    # 수업 흐름의 시간 배분은 코드가 아니다
    assert check_material(good + "\n2차시(10-15분) 활동1(10-15분) 1단계(05-10)", PICKED) == []

    # 원문 en dash 코드를 하이픈으로 써도 같은 코드다
    assert check_material(good.replace("9사(지리)12-02", "4사01-01"), [{"code": "4사01–01"}]) == []


def test_parse_picks():
    for text, want in {
        "1": [0], "1, 3": [0, 2], "1번이랑 9번": [0], "3번 1번": [2, 0], "2로 해줘": [1],
        "3·1 운동": [], "6.25 전쟁": [], "1차시 분량으로 줄여줘": [], "환경 보전": [],
    }.items():
        assert parse_picks(text, 5) == want, text


if __name__ == "__main__":
    test_check_material()
    test_parse_picks()
    print("ok")
