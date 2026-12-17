#!/usr/bin/env python3
"""성취기준 검색 진입점. 화면(app.py, chat.py)과 CLI가 모두 여기를 거친다.

사전 준비: python build_index.py (최초 1회, 임베딩 캐시 생성)

사용 예:
    python search.py --school_level 고등학교 --subject 사회 \
        --topic "개발과 환경 보전 중 무엇을 우선할 것인가"
"""
import argparse
import re

from keyword_search import keyword_search


def load_embedding_index():
    """임베딩 인덱스. 캐시(index/)나 torch가 없으면 None — BM25만으로도 검색은 된다.

    import를 안에 두는 이유: hybrid_search/embedding_search가 모듈 로드 시점에 torch를
    가져와서, 바깥에 두면 torch 없는 환경에서 BM25 폴백까지 같이 죽는다.
    """
    try:
        from embedding_search import EmbeddingIndex

        return EmbeddingIndex()
    except (FileNotFoundError, ImportError):
        return None


def search_standards(topic, scoped, index=None, top_k=5, fusion="weighted"):
    """슬롯으로 좁힌 후보(scoped)에서 주제와 관련된 성취기준을 [(record, score)]로.

    index가 있으면 하이브리드, 없으면 BM25만. 둘 다 BM25 0건이면 빈 리스트다.
    """
    if index is None:
        return [(r, s) for r, s, _ in keyword_search(topic, scoped, top_k=top_k)]
    from hybrid_search import hybrid_search

    return hybrid_search(topic, scoped, index, top_k=top_k, fusion=fusion)


# "1, 3", "1번이랑 3번", "2로 해줘"는 선택이고 "3·1 운동", "1차시로 줄여줘"는 아니다.
_PICK = re.compile(
    r"[\d\s,와과및]+(?:으로|로|만|이요|요)?\s*(?:해\s?줘|해\s?주세요|할게요?|선택|골라\s?줘)?[.!]?"
)


def parse_picks(text, n):
    """번호로 고른 메시지면 0부터 세는 위치 목록("1, 3번" -> [0, 2]), 아니면 [].

    숫자가 있다고 다 선택으로 보면 새 주제 "3·1 운동"이 1·3번 선택이 된다.
    범위 밖 숫자는 버린다.
    """
    if not (re.search(r"\d\s*번", text) or _PICK.fullmatch(text.strip())):
        return []
    nums = [int(x) for x in re.findall(r"\d+", text)]
    return list(dict.fromkeys(i - 1 for i in nums if 1 <= i <= n))


def main():
    from data_loader import filter_by_slots, load_records

    ap = argparse.ArgumentParser()
    ap.add_argument("--school_level", required=True, help="예: 초등학교/중학교/고등학교/특수교육")
    ap.add_argument("--subject", required=True, help="예: 사회, 국어, 수학 ...")
    ap.add_argument("--topic", required=True, help="사용자가 말한 토론 주제(자유 문장)")
    ap.add_argument("--top_k", type=int, default=10)
    ap.add_argument("--fusion", default="weighted", choices=["weighted", "rrf"],
                    help="결합 방식. 기본 weighted (RRF는 비교용)")
    args = ap.parse_args()

    all_records = load_records(doc_type="achievement_standard")
    scoped = filter_by_slots(all_records, school_level=args.school_level, subject=args.subject)
    print(f"슬롯 필터링 후 후보: {len(scoped)}건 "
          f"({args.school_level} · {args.subject})")

    if not scoped:
        print("해당 학년/과목 조합의 성취기준이 없습니다.")
        return

    index = load_embedding_index()
    if index is None:
        print("(임베딩 인덱스 없음 — BM25만 사용)")
    results = search_standards(args.topic, scoped, index, top_k=args.top_k, fusion=args.fusion)

    print(f"\n주제: {args.topic!r}\n")
    for i, (record, score) in enumerate(results, 1):
        print(f"[{i}] score={score:.4f}  {record['code']}  ({record['area']})")
        print(f"    {record['content']}")
        print()


if __name__ == "__main__":
    main()
