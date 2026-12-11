# Notion Reference Curator

문헌 검색, 원문 읽기, 학위논문 계획과 집필, Notion 자료 보존을 한 패키지에서 수행하는 개인용 연구 플러그인입니다.

## 사용

플러그인을 설치하고 새 대화를 시작합니다. 하고 싶은 작업을 말하거나 스킬을 직접 선택합니다. 자료실 검색과 저장에는 연결된 Notion 계정이 필요합니다.

| 스킬 | 사용 예 |
| --- | --- |
| [`explore-research`](notion-reference-curator/skills/explore-research/SKILL.md) | “회의 중에 참고할 수 있게 이 아이디어와 비슷한 연구가 있는지 웹에서 알아봐줘.” |
| [`search-references`](notion-reference-curator/skills/search-references/SKILL.md) | “관광지 평가를 연구하려는데, 자료실에서 뭘 먼저 읽어야 할지 모르겠어.” |
| [`read-reference`](notion-reference-curator/skills/read-reference/SKILL.md) | “이 논문을 내 주장에 어디까지 쓸 수 있을까?” |
| [`plan-thesis`](notion-reference-curator/skills/plan-thesis/SKILL.md) | “이 주제로 논문을 쓰고 싶은데 어디서 시작하면 좋을까?” |
| [`write-thesis`](notion-reference-curator/skills/write-thesis/SKILL.md) | “조사 메모는 있는데 초고를 어디부터 쓰면 좋을까?” |
| [`notion-reference-curator`](notion-reference-curator/skills/notion-reference-curator/SKILL.md) | “이 논문을 원문과 한국어 연구 메모를 갖춰 자료실에 등록해줘.” |

학술 자료는 `논문 자료실` ↔ `레퍼런스 원문`, 비학술 자료는 `스크랩 자료실` ↔ `스크랩 원문`으로 보존합니다. 각 자료마다 본 항목과 실제 확보한 원문 항목을 연결합니다. 원문이 없으면 빈 원문 페이지를 만들지 않습니다.

어디에서 막혔는지 말하면 Curator가 지금 내려야 할 판단과 해볼 만한 다음 행동을 제안합니다. 문헌 찾기, 원문 설명, 목차나 초고 쓰기를 맡기면 요청한 결과까지 작성합니다.

회의와 아이디어 탐색에는 웹 검색을 사용할 수 있습니다. 확인한 범위와 링크를 공유해 다음에 읽거나 등록할 후보를 고릅니다. 연구계획서, 초안, 본안의 근거는 자료실에 등록된 원문에서 확인합니다. 새 자료는 등록을 마치고 연결된 원문을 다시 읽은 뒤 문서에 사용합니다. 인용에는 자료실 항목과 원문 링크, 판본, 해당 구절의 위치를 붙입니다. 문장을 수정할 때 같은 원문이 새 문장을 뒷받침하는지 확인합니다.

회의에서 나온 자료를 문서에 쓰려면 어떤 원문이 필요한지 먼저 알려줍니다. Curator에 원문 확보와 등록을 맡기거나 가지고 있는 파일을 제공할 수 있습니다. 원문이 준비되는 동안 연구 질문, 범위, 목차처럼 진행할 수 있는 부분을 작성합니다.

문헌 추가는 멀티 에이전트를 지원하는 환경에서 **문헌 1건당 전담 에이전트 1개**를 기본으로 합니다. 각 담당자가 원문 확인부터 메모·썸네일·저장·읽기 검증까지 맡고, 메인 에이전트는 공통 준비·중복 배정 방지·결과 취합을 수행합니다. 실행 한도를 넘는 문헌은 대기시키고 자리가 나는 즉시 투입합니다. 멀티 에이전트 도구가 없는 환경에서는 해당 제약을 알리고 지원되는 경로로 진행합니다. 자세한 규칙은 [문헌별 병렬 등록 지침](notion-reference-curator/skills/notion-reference-curator/references/parallel-imports.md)에 있습니다.

PDF는 내장 텍스트를 먼저 추출하고 문제가 있는 페이지만 GPT 자체 이미지 이해로 전사합니다. 전사와 요약을 구분하며, 읽지 못한 부분을 추측해 채우지 않습니다. 학술 자료에는 한국어 설명, MLA/APA 인용, 네 항목의 정성적 별점 표, 개별 GPT 애니메이션 썸네일이 포함됩니다. 썸네일은 본문 첫 이미지이고 관계 속성으로 원문을 연결합니다.

## 실행 환경

| 환경 | 실행 경로 | 필요한 도구 |
| --- | --- | --- |
| ChatGPT Chat | 연결된 Notion 앱 | 접근 가능한 Notion DB, 현재 대화의 파일/PDF 도구, 썸네일용 GPT 이미지 생성 |
| Codex | 인증된 `ntn` CLI 또는 Notion 앱 | 로컬 도우미 실행에는 Python 3, `pypdf`, `pdftotext`, `ntn` |

이 패키지는 새 서버를 운영하지 않는 스킬 중심 플러그인입니다. `.app.json`은 현재 확인된 Notion 앱을 필수 의존성으로 선언합니다. 플러그인 설치로 현재 대화에 없는 파일 업로드·이미지 생성 도구가 새로 생기는 것은 아닙니다. 사용할 수 없는 단계는 미완료로 보고합니다. 자세한 ChatGPT 경로는 [실행 지침](notion-reference-curator/skills/notion-reference-curator/references/chatgpt-runtime.md)에 있습니다.

설치와 패키지 갱신은 문헌 등록 권한이 아닙니다. 실제 자료 저장 요청을 받았을 때만 Notion에 기록하고 결과를 다시 읽어 검증합니다.

## 패키지와 보존

- 플러그인 루트: `notion-reference-curator/plugin.json`
- 스킬: `notion-reference-curator/skills/*/SKILL.md`
- 원본 파일 해시: `source-import.json`
- 패키징: `python3 tools/package.py --output /absolute/output-directory`

패키징 도구는 Git HEAD에 저장된 플러그인 파일만 ZIP에 넣고 각 파일 해시, 커밋 및 ZIP 해시를 출력합니다. 인증정보, 실행 기록, 문헌 PDF, 노션 내용, 캐시 파일은 패키지에 포함하지 않습니다. 개인 Notion 대상 식별자가 포함된 구성으로 GitHub 저장소는 비공개입니다. 기존 로컬 스킬과 논문 저장소는 변경하지 않습니다.

## 검증 범위

패키지 구조·매니페스트·참조 파일·원본 도우미 보존·기존 회귀 검사를 확인합니다. 계정에 저장한 플러그인 파일을 다시 조회하고 GitHub 릴리스 ZIP도 내려받아 비교합니다. 연결된 Notion 앱의 읽기 전용 접근 확인과 실제 문헌 등록 완료는 서로 다릅니다. ChatGPT에서 전체 등록·OCR·이미지 업로드를 수행한 실사용 검증은 별도 실제 자료 요청을 통해 확인해야 합니다.
