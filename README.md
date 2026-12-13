# NinjaStudy

논문을 쓰다가 막힌 지점이나 지금 내려야 할 결정을 말하면 NinjaStudy가 해당 스킬을 선택합니다. 요청한 문서나 문단은 확보된 자료로 직접 작성합니다.

[자료실 설치 및 점검](ninjastudy/skills/install-library/SKILL.md) · [전체 스킬과 사용 예](ninjastudy/skills/ninjastudy/SKILL.md) · [문헌 12편과 설계 근거](ninjastudy/skills/ninjastudy/references/research-basis.md)

Notion 설치 시 프로젝트 DB에 상태별 표, 월간 타임라인, 주간 캘린더를 만들고 논문 자료실에도 같은 프로젝트를 탭으로 연결합니다. 프로젝트 원고에서는 인용 표시 자체를 자료실 문서에 연결합니다. PDF·TeX 등 정식 출력은 요청한 양식에 맞춰 별도로 만듭니다.

Google Drive는 [문헌 색인과 문서 탭](ninjastudy/skills/install-library/references/drive.md)을 사용합니다. Notion의 학술 자료는 `논문 자료실` ↔ `레퍼런스 원문`, 비학술 자료는 `스크랩 자료실` ↔ `스크랩 원문`으로 보존합니다. 각 자료마다 본 항목과 실제 확보한 원문 항목을 연결합니다. 원문이 없으면 빈 원문 페이지를 만들지 않습니다.

어디에서 막혔는지 말하면 NinjaStudy가 지금 내려야 할 판단과 해볼 만한 다음 행동을 제안합니다. 문헌 찾기, 원문 설명, 목차나 초고 쓰기를 맡기면 요청한 결과까지 작성합니다.

회의와 아이디어 탐색에는 웹 검색을 사용할 수 있습니다. 확인한 범위와 링크를 공유해 다음에 읽거나 등록할 후보를 고릅니다. 연구계획서, 초안, 본안의 근거는 자료실에 등록된 원문에서 확인합니다. 새 자료는 등록을 마치고 연결된 원문을 다시 읽은 뒤 문서에 사용합니다. 인용에는 자료실 항목과 원문 링크, 판본, 해당 구절의 위치를 붙입니다. 문장을 수정할 때 같은 원문이 새 문장을 뒷받침하는지 확인합니다.

회의에서 나온 자료를 문서에 쓰려면 어떤 원문이 필요한지 먼저 알려줍니다. NinjaStudy에 원문 확보와 등록을 맡기거나 가지고 있는 파일을 제공할 수 있습니다. 원문이 준비되는 동안 연구 질문, 범위, 목차처럼 진행할 수 있는 부분을 작성합니다.

문헌 추가는 멀티 에이전트를 지원하는 환경에서 **문헌 1건당 전담 에이전트 1개**를 기본으로 합니다. 각 담당자가 원문 확인부터 메모·썸네일·저장·읽기 검증까지 맡고, 메인 에이전트는 공통 준비·중복 배정 방지·결과 취합을 수행합니다. 실행 한도를 넘는 문헌은 대기시키고 자리가 나는 즉시 투입합니다. 멀티 에이전트 도구가 없는 환경에서는 해당 제약을 알리고 지원되는 경로로 진행합니다. 자세한 규칙은 [문헌별 병렬 등록 지침](ninjastudy/skills/register-reference/references/parallel-imports.md)에 있습니다.

PDF는 내장 텍스트를 먼저 추출하고 문제가 있는 페이지만 호스트의 이미지 이해 기능으로 전사합니다. 전사와 요약을 구분하며, 읽지 못한 부분을 추측해 채우지 않습니다. 학술 자료에는 한국어 설명, MLA/APA 인용, 네 항목의 정성적 별점 표, 문헌별 썸네일이 포함됩니다. 썸네일은 본문 첫 이미지이고 관계 속성으로 원문을 연결합니다.

## 호스트별 설치와 업데이트

기존 Notion Reference Curator와 NinjaStudy를 먼저 확인하세요. 같은 설치 경로에서는 기존 항목을 갱신하고 미설치 환경에서만 새로 추가합니다. 수동 설치본에 로컬 변경이 있으면 별도로 보존하고 중복 활성화를 피하세요. 앱을 다시 열거나 새 대화에서 ninjastudy와 register-reference가 보이는지 확인합니다.

- ChatGPT와 Codex에서는 기존 notion-reference-curator 식별자를 유지합니다.
- Gemini Antigravity에서는 저장소 안의 ninjastudy 폴더 전체를 숨김 파일과 함께 ~/.gemini/config/plugins/ninjastudy 에 배치합니다.
- Claude Code에서는 /plugin marketplace add devninjadev/NinjaStudy 후 /plugin install notion-reference-curator@ninjastudy 를 실행합니다. 갱신할 때는 /plugin marketplace update ninjastudy 후 /plugin update notion-reference-curator@ninjastudy 를 사용합니다.
- Hermes에서는 활성 프로필에서 hermes plugins validate ./ninjastudy 로 검사합니다. 하위 경로를 지원하면 hermes plugins install 'https://github.com/devninjadev/NinjaStudy.git#ninjastudy' --ref COMMIT_SHA --no-enable 로 검토한 커밋을 설치합니다. 설치 목록의 ID와 파일을 확인하고 hermes plugins enable ID 로 활성화합니다. 갱신 시에도 출처와 설치본을 대조하고 로컬 변경을 보존하세요.

Hermes에서 커뮤니티 패키지 경고가 발생하면 설치를 중지하고 해당 커밋의 검사 결과를 검토하세요. 포함된 로컬 도구는 Notion API 호출에 ntn, PDF 추출에 pdftotext를 사용하며 사용자가 별도로 선택한 Apple OCR 경로에서는 Swift 컴파일러도 호출합니다. 전역 검사 설정은 유지하세요.

GPT와 Gemini는 내장 이미지 생성기를 사용합니다. Claude와 Hermes는 개별 작품의 퍼블릭 도메인 또는 CC0 근거를 확인하고 주제에 맞춰 16:9로 자릅니다. 로컬 처리에는 Pillow가 필요합니다. [선정·검수·크롭 절차](ninjastudy/skills/register-reference/references/thumbnails.md)를 따르세요.

## 실행 환경

자료실 설치는 연결된 [Notion MCP](ninjastudy/skills/install-library/references/mcp.md)에서 셸 없이 실행할 수 있습니다. 인증된 `ntn`을 쓰는 설치 경로도 제공됩니다.

| 환경 | 실행 경로 | 필요한 도구 |
| --- | --- | --- |
| ChatGPT Chat | 연결된 Notion 앱 | 접근 가능한 Notion DB, 현재 대화의 파일/PDF 도구, 썸네일용 GPT 이미지 생성 |
| Codex | 인증된 `ntn` CLI 또는 Notion 앱 | 로컬 도우미 실행에는 Python 3, `pypdf`, `pdftotext`, `ntn` |

이 패키지는 새 서버를 운영하지 않는 스킬 중심 플러그인입니다. 저장소 앱을 필수로 선언하지 않습니다. 자료실 작업 시 선택한 계정의 Notion 또는 Google Drive 도구가 실행 환경에 연결되어 있어야 합니다. 플러그인 설치로 현재 대화에 없는 파일 업로드·이미지 생성 도구가 새로 생기는 것은 아닙니다. 사용할 수 없는 단계는 미완료로 보고합니다. 자세한 ChatGPT 경로는 [실행 지침](ninjastudy/skills/register-reference/references/chatgpt-runtime.md)에 있습니다.

설치와 패키지 갱신은 문헌 등록 권한이 아닙니다. 실제 자료 저장 요청을 받았을 때만 Notion에 기록하고 결과를 다시 읽어 검증합니다.

기존 설치를 제자리에서 갱신하기 위해 레지스트리 식별자 `notion-reference-curator`를 사용합니다. 화면 표시명은 NinjaStudy이고 라우터 이름은 `ninjastudy`입니다.

## 패키지와 보존

- 플러그인 루트: `ninjastudy/plugin.json`
- 스킬: `ninjastudy/skills/*/SKILL.md`
- 원본 파일 해시: `source-import.json`
- 패키징: `python3 tools/package.py --output /absolute/output-directory`

패키징 도구는 Git HEAD에 저장된 플러그인 파일만 ZIP에 넣고 각 파일 해시, 커밋 및 ZIP 해시를 출력합니다. 인증정보, 실행 기록, 문헌 PDF, 노션 내용, 캐시 파일은 패키지에 포함하지 않습니다. 설치할 워크스페이스에서 페이지와 데이터 소스 ID를 확인합니다. 기존 로컬 스킬과 논문 저장소는 변경하지 않습니다.
