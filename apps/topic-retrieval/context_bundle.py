"""검색으로 찾은 성취기준의 course를 가지고, 계획안 생성에 필요한 나머지
3종 문서(purpose_goals/content_system/teaching_assessment)를 묶어서 가져온다.

주의: course 표기 단위가 문서 타입마다 다르다.
- achievement_standard: "공통수학1" (특정 코스로 좁혀짐)
- purpose_goals/teaching_assessment: "공통수학1, 공통수학2" (여러 코스가 묶인
  그룹 단위 문서라서). 그래서 쉼표로 쪼갠 목록 안에 정확히 있는지로 매칭한다.

문자열 포함 관계("화학" in "화학 반응의 세계")로 매칭하면 이름이 겹치는 다른 과정까지
걸린다 — 화학 수업에 진로선택 "화학 반응의 세계"의 성격·목표·교수학습이 같이 들어갔다.
일반 교과 과정 155개 중 29~31개가 이랬다. "·", "/"는 "기술·가정", "실과(기술 · 가정)/정보"
처럼 과정 이름 안에 쓰여서 구분자로 보지 않는다.
"""
from collections import defaultdict

from data_loader import load_records, DEFAULT_PATH


def load_all_by_type(path=DEFAULT_PATH):
    """전체 doc_type을 한 번에 로드해서 {doc_type: [record, ...]} 로 묶어둔다.
    같은 요청 안에서 여러 코스를 조회할 거면 이걸 한 번만 불러서 재사용하면 된다."""
    by_type = defaultdict(list)
    for r in load_records(path):
        by_type[r["doc_type"]].append(r)
    return by_type


def _course_matches(record_course, target_course):
    if record_course is None or target_course is None:
        return record_course == target_course
    return target_course in [c.strip() for c in record_course.split(",")]


def get_course_context(by_type, school_level, subject, course):
    """school_level/subject/course로 purpose_goals, content_system,
    teaching_assessment를 각각 찾아서 반환한다. (achievement_standard는 이미
    검색으로 찾은 상태라 여기서는 다루지 않음.)"""

    def find(doc_type):
        return [
            r for r in by_type.get(doc_type, [])
            if r["school_level"] == school_level
            and r["subject"] == subject
            and _course_matches(r.get("course"), course)
        ]

    return {
        "purpose_goals": find("purpose_goals"),
        "content_system": find("content_system"),
        "teaching_assessment": find("teaching_assessment"),
    }


def get_context_for_standards(by_type, school_level, subject, picked):
    """선택한 성취기준들의 과정마다 맥락을 가져와 합친다 (같은 문서는 한 번만).

    검색 1위의 과정이 아니라 **고른 성취기준의 과정**을 쓴다. 과정을 "(전체)"로 두고
    1위와 다른 과정의 성취기준을 고르면 맥락이 어긋나기 때문이다.
    """
    merged = {}
    for course in dict.fromkeys(r["course"] for r in picked):
        for doc_type, docs in get_course_context(by_type, school_level, subject, course).items():
            have = merged.setdefault(doc_type, [])
            seen = {d["_id"] for d in have}
            have += [d for d in docs if d["_id"] not in seen]
    return merged


def single_course(picked):
    """고른 성취기준이 한 과정에서만 나왔으면 그 과정명, 여러 과정이면 None."""
    courses = {r["course"] for r in picked}
    return courses.pop() if len(courses) == 1 else None


if __name__ == "__main__":
    # 간단 확인용: 검색 없이 course만 지정해서 나머지 3종이 잘 묶이는지 본다.
    by_type = load_all_by_type()
    bundle = get_course_context(by_type, "고등학교", "수학", "공통수학1")
    for doc_type, records in bundle.items():
        print(f"{doc_type}: {len(records)}건")
        for r in records[:2]:
            print("  -", r["text"][:80])
