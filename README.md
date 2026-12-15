# edu-agent-lab

교사의 수업 준비를 돕는 AI 에이전트를 만들어가는 저장소입니다. 수업 주제를 말하면 **국가교육과정(NCIC)
성취기준**을 찾아 주고, 교사가 고른 성취기준만 근거로 수업계획안·활동지·퀴즈·토론 자료를 만듭니다.

![주제를 입력하면 관련 성취기준을 번호로 보여준다](docs/topic-retrieval/images/chat-pick.png)

번호로 고르면 자료가 만들어지고, 이어서 대화로 고칩니다.

![고른 성취기준을 근거로 만든 토론 자료](docs/topic-retrieval/images/chat-material.png)

## 어떻게 동작하나

```
학교급·과목·자료 유형 선택 (드롭다운)
   ↓
주제 입력 ──→ 성취기준 검색      슬롯 필터 + BM25 + 임베딩
   ↓
교사가 성취기준 선택
   ↓
자료 생성 ──→ 자동 점검          항목 누락, 고르지 않은 성취기준 인용
   ↓
대화로 수정 (반복, 매번 점검)
   ↓
마크다운 다운로드 / Notion 저장
```

- **학교급·과목은 대화에서 추출하지 않고 직접 고릅니다.** 추출이 틀리면 엉뚱한 학교급의 자료가
  나오는데, 사용자는 그 사실을 알기 어렵습니다.
- **성취기준은 LLM이 아니라 교사가 고릅니다.** LLM이 성취기준을 섞거나 지어내면 교육과정 근거라는
  목적이 무너집니다.
- **찾는 것이 없으면 없다고 답합니다.** 비슷한 것을 억지로 보여주지 않습니다.

## 시작하기

```bash
git clone https://github.com/edu-agent-lab/edu-agent-lab.git
cd edu-agent-lab
cp .env.example .env          # 키 입력. 모든 앱이 이 파일 하나를 읽는다

cd apps/topic-retrieval
pip install -r requirements.txt
python build_index.py         # 최초 1회. 임베딩 모델(1GB대)을 받아 인덱스를 만든다
streamlit run chat.py
```

| `.env` | 필요한 곳 |
|---|---|
| `OPENAI_API_KEY` | 자료 생성, Notion 검색의 분류·요약. 없어도 성취기준 검색은 된다 |
| `OPENAI_MODEL` | 비우면 `gpt-4o-mini` (2027-01-14 종료 예정, 대체 모델 `gpt-6-luna`) |
| `NOTION_TOKEN` | Notion 검색·저장. Node.js(`npx`)도 필요하다 |

> **`.env`에 `OPENAI_MODEL=gpt-5-mini`가 남아 있다면 비우세요.** 2026-12-11에 종료된 모델이라 생성이
> 404로 실패합니다.

`build_index.py`를 건너뛰어도 키워드 검색(BM25)만으로 동작합니다.

## 구성

| 폴더 | 내용 | 실행 |
|---|---|---|
| [`apps/topic-retrieval`](apps/topic-retrieval) | 성취기준 검색 + 수업자료 생성 (프로젝트 2) | `streamlit run chat.py` (대화)<br>`streamlit run app.py` (한 화면) |
| [`apps/notion-search`](apps/notion-search) | Notion 팀스페이스의 수업 자료를 자연어로 검색·요약 (프로젝트 1) | `streamlit run app.py` |
| [`apps/ncic-crawler`](apps/ncic-crawler) | NCIC 교육과정 크롤러. 결과 9,939건이 저장소에 있어 다시 돌릴 필요는 없다 | — |
| [`docs`](docs) | 설계, 평가, 골든셋, 생성 샘플 | — |

## 진행 상황

| 단계 | 상태 |
|---|---|
| 프로젝트 1: Notion 검색·요약 | 완료. 골든셋 21/21 |
| 프로젝트 2: 성취기준 검색 | 완료. 공식 골든셋 19/19, 더 어려운 방식 비교용 케이스 14/19 |
| 프로젝트 2: 자료 생성 · 대화형 수정 · Notion 저장 | 완료 |
| 프로젝트 2: 생성 품질 평가 | 일부. 형식과 성취기준 인용은 자동 점검, 내용 충실도는 아직 평가하지 않음 |
| 종합: 여러 서비스를 엮은 에이전트 | 예정 |

## 더 읽을거리

- [검색 방식 비교와 선정 근거](docs/topic-retrieval/evaluation.md)
- [NCIC 데이터 특성과 필터 설계](docs/topic-retrieval/data-notes.md)
- [생성 프롬프트에 무엇이 들어가나](docs/topic-retrieval/generation-notes.md)
- [생성 샘플 4종](docs/topic-retrieval/samples)
- [프로젝트 2 전략 문서](docs/topic-retrieval/rag-strategy.html) · [프로젝트 1 설계](docs/notion-search/design.md)
