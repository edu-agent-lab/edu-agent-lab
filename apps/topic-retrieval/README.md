# topic-retrieval — NCIC 성취기준 검색 + 수업자료 생성 (프로젝트 2)

학년/과목/주제를 주면 `ncic-crawler`가 만든 `ncic_2022_rag.jsonl`(9,939건)에서
관련 성취기준을 찾고, 고른 성취기준으로 수업자료를 생성한다. 검색 진입점은
`search.search_standards()` 하나이고 화면·CLI가 모두 이걸 쓴다 — 에이전트 도구로 붙일 자리다.

**공식 골든셋 19/19, 방식 비교용 케이스 14/19 (deferred 3건 제외).**
어느 방식을 왜 골랐는지는 [`docs/topic-retrieval/evaluation.md`](../../docs/topic-retrieval/evaluation.md),
데이터 특성과 필터 설계는 [`data-notes.md`](../../docs/topic-retrieval/data-notes.md).

| 파일 | 역할 |
|---|---|
| `chat.py` / `app.py` | 대화형 화면 / 한 화면에서 검색·생성 |
| `search.py` | 검색 진입점 `search_standards`, 번호 선택 해석 `parse_picks`, CLI |
| `hybrid_search.py` · `keyword_search.py` · `embedding_search.py` | 결합 · BM25 · dense |
| `data_loader.py` | 데이터 로드, 슬롯 필터, 드롭다운 선택지 |
| `context_bundle.py` · `content_areas.py` | 고른 성취기준의 과목 맥락 조회 · 내용 체계에서 관련 영역만 추출 |
| `generate.py` | 프롬프트, 생성·수정, 자동 점검 `check_material` |
| `notion_save.py` · `llm_client.py` | Notion 저장 · OpenAI 호출 |
| `build_index.py` · `eval.py` · `test_rules.py` | 인덱스 생성 · 검색 평가 · 규칙 점검 |

## 검색 방식

1. **슬롯 필터(정확 매칭)**: 학년/과목으로 후보를 먼저 좁힌다 (`data_loader.filter_by_slots`)
2. **키워드 검색(주력)**: 주제 문장을 문자 2-gram으로 토큰화해 BM25로 랭킹을 매긴다
   (`keyword_search.py`). 원래 형태소 분석(kiwipiepy)을 썼는데, BM25가 순위를 주도하는
   구성에서는 2-gram이 나았다(Top-1 6/10 -> 8/10) — 분석기가 "저작권"을 "저작"으로
   쪼개는 손실이 드러나기 때문이다. 의존성도 하나 줄었다.
   **BM25가 0건이면 "관련 자료 없음"으로 끝낸다** — 코사인에는 전역 임계값을 둘 수 없어서
   (0건 정답 질의의 1위 코사인 0.569 > 정답 있는 질의 0.497) 이게 유일하게 작동하는
   "결과 없음" 신호다. 매칭 대상은 `content + area`(성취기준 문장 +
   영역명) — 실험해보니 이게 재현율/정밀도 둘 다 제일 나았다:
   - `content`만 쓰면: 같은 영역(예: "생물의 한살이")의 다른 코드에만 있는 표현을 놓침
   - `text`(해설+고려사항까지 포함) 전체를 쓰면: 무관한 코드가 해설에 스친 단어 때문에
     걸려서 노이즈 발생 (예: "식물의 한살이" 검색에 "식물의 구조와 기능" 단원까지 상위권 오염)
   - `content + area`: 같은 영역 내 표현은 area로 잡히고, 무관한 영역의 지엽적 언급은
     안 걸림. `data_loader.load_records()`가 로드 시점에 `search_text` 필드로 미리 만들어둠
3. **임베딩 검색(dense)**: 로컬 임베딩 모델([`dragonkue/BGE-m3-ko`](https://huggingface.co/dragonkue/BGE-m3-ko),
   BAAI/bge-m3의 한국어 파인튜닝판)로 주제와 성취기준 간 코사인 유사도를 계산한다
   (`embedding_client.py`, `embedding_search.py`) — 표현이 달라도(예: "환경 보전" vs
   원문 "지속가능한 발전") 찾을 수 있음. OpenAI API 대신 로컬에서 돌기 때문에 API
   키/비용이 없는 대신, 최초 실행 시 모델(0.6B 파라미터)을 다운로드하고 추론도
   로컬 CPU/GPU로 하는 만큼 API 호출보다 느림
4. **하이브리드**: BM25를 기준선으로 두고 dense를 가산한다 — `bm25_정규화 + 0.5 * 코사인`
   (`hybrid_search.py`). RRF는 쓰지 않는다: 순위만 쓰고 점수 크기를 버려서 양쪽 골든셋에서
   일관되게 나빴다(통과 28/38 vs 가중합 32/38). `--fusion rrf`로 비교만 할 수 있게 남겨뒀다

## 준비

```bash
pip install -r requirements.txt
python build_index.py  # 성취기준 전체(5700여건)를 한 번 임베딩해서 index/에 캐싱
```

키는 **저장소 루트 `.env` 하나**에서 읽는다 (`cp .env.example .env`). 검색은 키 없이도
되고, 수업자료 생성에만 `OPENAI_API_KEY`가 필요하다. `build_index.py`는 첫 실행 시
`dragonkue/BGE-m3-ko` 가중치를 허깅페이스에서 다운로드한 뒤(1GB대), 5700여 건을 CPU로
전부 인코딩한다 — API 호출과 달리 시간이 좀 걸릴 수 있다. 캐시는 `.gitignore`되어 있어
커밋되지 않으니, 다시 받으면 각자 한 번씩 돌려야 한다.

## 실행

**화면** — 슬롯(학교급·과목·과정)을 드롭다운으로 고르고 주제만 자유 입력한다.

```bash
streamlit run app.py
```

![검색 결과에서 근거로 쓸 성취기준을 체크한다](../../docs/topic-retrieval/images/app-search.png)

슬롯을 자연어에서 뽑지 않는 이유: 선택지가 데이터에서 그대로 나오고(학교급 3개, 과목
11~15개, 과정은 초·중 1개 / 고등학교 최대 19개) 고를 수 있는 규모다. 그리고 슬롯은
"비슷하면 통과"가 아니라 맞거나 틀린 조건이라, 추출이 틀리면 엉뚱한 학교급 성취기준으로
자료가 만들어지는데 **사용자는 그게 틀렸는지 모른다**. 주제만 자유 입력으로 두면 어휘가
어긋나도 임베딩이 받아낸다.

특수교육·전문교과·계열선택 과목은 기본 제외다(전체의 57%, 성격이 다르다). 사이드바
체크박스로 켤 수 있다.

검색 결과 아래에 고른 성취기준이 속한 과정의 **성격·목표·내용 체계·교수학습 및 평가**를 함께 펼쳐 보여준다
(`context_bundle`). 자료를 만들 때 LLM에 함께 넘기는 내용이다.

**대화 화면 (멀티턴)** — 슬롯은 같은 드롭다운, 그 뒤는 채팅으로 진행한다.

```bash
streamlit run chat.py
```

![주제를 말하면 성취기준 후보를 번호로 보여준다](../../docs/topic-retrieval/images/chat-pick.png)

주제 입력 -> 성취기준 검색 -> 번호로 선택("1, 3") -> 생성 -> 수정 요청 반복("1차시로
줄이고 활동지를 더 쉽게"). 대화가 맡는 건 주제와 생성 후 수정뿐이고 슬롯은 위 이유로
드롭다운이다. 성취기준 선택도 LLM을 거치지 않고 규칙으로 읽는다 —
"1, 3"이나 "2번으로 해줘"는 선택이고, "3·1 운동"처럼 숫자가 든 다른 말은 새 주제로 검색한다. 수정할 때는
[처음 프롬프트, 최신 자료, 이번 요청]만 넘겨서(`generate.revise_material`) 근거 성취기준과
맥락을 유지하면서 프롬프트가 버전마다 불어나지 않게 한다.

자료가 나오면 **Notion에 저장** 버튼으로 페이지를 만든다(`notion_save.py`). 기본 위치는
팀스페이스 "실전 프로젝트 2" 페이지 아래이고 `.env`의 `NOTION_PARENT_PAGE_ID`로 바꾼다.
notion-search와 같은 로컬 MCP 서버(`npx @notionhq/notion-mcp-server`)와 `NOTION_TOKEN`을
쓰므로 Node가 필요하다. 본문은 마크다운 엔드포인트(`API-update-page-markdown`)로 그대로
넣는다 — 루브릭 같은 마크다운 표도 Notion 표로 바뀐다.

**CLI** — 같은 입력을 인자로 받는다.

```bash
python search.py --school_level 고등학교 --subject 사회 \
    --topic "개발과 환경 보전 중 무엇을 우선할 것인가"
```

## 평가

### 검색

```bash
python eval.py                            # 공식 골든셋 (19건)
python eval.py --compare                  # 단계별(filter/bm25/embed/hybrid) + 결합 방식 비교
python eval.py --golden method --compare  # 방식 비교용 케이스 (22건)
python eval.py --golden method --case nr-topic-01 -v
```

케이스셋이 둘이다. 공식 골든셋(`golden-set.jsonl`)은 course까지 좁힌 단일 정답이라
방식 간 차이를 거의 못 가른다. 방식 선정은 `method-comparison-cases.jsonl`(`nr-*`, 복수 정답·
must_not·0건·어휘불일치·특수교육 포함)로 했다. 자세한 건 `evaluation.md`.

지표는 recall@3/@10, MRR, Top-1, 메타(필터 누수), 노이즈(must_not)다. 통과 조건은
"정답 전부 Top-10 + 노이즈 0 + Top-1 맞음 + 메타 1.00"이다.

### 생성 — 자동 점검

정답이 없는 산출물이라 "좋은 자료인가"는 사람이 본다. 대신 **어기면 안 되는 것**은
생성·수정할 때마다 `generate.check_material`이 결정적으로 확인하고, 걸리면 화면에 경고를 띄운다.

- 8개 항목 헤딩이 다 있는가
- 고르지 않은 성취기준 코드를 인용하지 않았는가 (코드 패턴은 데이터의 5,288종 전부로 검증)

```bash
python test_rules.py   # 자동 점검과 번호 선택 해석. LLM·인덱스 불필요
```

## 아직 안 한 것 / 다음에 볼 것

- 생성 품질의 나머지(배경 읽기 자료가 근거 밖 사실을 넣었는가 등): 결정적으로 못 보는 부분이라
  체크리스트 + LLM 판정이 필요하다
- `grade_band` 필터: 표기가 4종으로 깨져 있어 정규화 선행 필요 (data-notes.md 참고)
- 서술 문서(purpose_goals/content_system/teaching_assessment) 인덱스:
  골든셋에 `deferred` 케이스 3건을 남겨뒀다. 벡터 파일 1개 + 도구 1개면 켤 수 있다
- reranker: 남은 실패 중 `nr-semantic-01`이 첫 후보
