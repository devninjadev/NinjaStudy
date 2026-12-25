# Changes

## 2.8.0 · 병렬 번역과 독립 교열, 문헌별 썸네일 구도

주 에이전트가 용어와 형식을 정하고 여러 번역자에게 구간을 동시에 배정합니다. 별도 교열자가 원문과 대조하면 주 에이전트가 수정안을 검토해 한 편으로 통합합니다. 새 썸네일은 주제를 보여 주는 행동과 장소를 우선하고, 책상에 앉은 구도는 주제나 사용자 요청에 필요한 경우에 씁니다.

## 2.6.4 · Notion 해설 서식

해설의 강조, 코드, 링크와 목록을 Notion 서식으로 저장하고 다시 읽어 확인합니다. 들여쓴 목록은 한 단계로 펼칩니다.

## 2.6.3 · PDF 문자 검수

사설 영역 문자와 대체 문자가 남은 페이지를 표시하고, 검수한 전사본이 바뀌면 게시를 중단합니다.

## 2.6.2 · 호스트별 문헌 썸네일

Antigravity, Claude Code, Hermes 설치 지원과 문헌별 생성·퍼블릭 도메인 검수, 16:9 크롭 및 출처 기록을 추가했습니다.

## 2.5.0 · Notion 프로젝트와 원고 인용

프로젝트 일정과 작업 관계, 세 가지 보기, 논문 자료실의 연결 표를 설치하고 검증합니다. 원고의 본문 인용은 확인한 문헌 또는 스크랩 항목으로 연결합니다.

## 2.4.3 · 등록 경로 검증

Drive 파일의 상위 폴더와 시트 열을 확인하고 외부 텍스트는 수식으로 실행하지 않습니다.

## 2.4.2 · 문헌 해설 검증

두 저장소의 다섯 섹션 작성 규격을 통합하고 Docs 평가표·양식별 인용과 Sheets 20개 열을 재검증합니다.

## 2.4.1 · 저장소 앱 독립 설치

설치 의존성 없이 선택한 서비스의 연결 도구를 실행할 때 확인합니다.

## 2.4.0 · 자료실 계정 선택

Notion과 Google Drive 설치 시 계정과 위치를 확인하고 설정 문장을 출력합니다.

## 2.3.0 · 문답 지도

과제 주제만 제시하면 학생의 첫 판단을 듣고 다음 질문을 고릅니다. 막히면 시범을 보이고, 설명이나 결과물을 요청하면 해당 작업으로 전환합니다.

## 2.2.0 · 논문 지도

연구자가 가져온 자료에서 판단이 막힌 곳을 찾아 실제 수정안으로 이어지도록 지도 스킬을 다시 썼습니다. 회의 자료를 원고로 옮길 때 출처와 판본을 확인하고, 연구 질문이 바뀌면 목차와 서론을 함께 검토합니다.

## 2.1.2 · Notion MCP 설치

CLI 없이 사용할 수 있는 MCP 설치와 검증 절차를 추가했습니다. 새 자료실의 시작 페이지와 원문 DB는 닌자 아이콘을 사용합니다. 기존 원문 관계도 계속 인식합니다.

## 2.1.1 · 저장소 링크와 게시 검증

GitHub 저장소 링크를 NinjaStudy로 갱신했습니다. 게시할 자료실을 검토한 ID로 확인하고, 중단된 원문 정리를 안전하게 재개합니다.

## 2.1.0 · 자료실 설치

새 워크스페이스에 빈 연구 자료실을 구성하는 설치 스킬을 추가했습니다. 기존 자료실은 선택한 시작 페이지와 실제 연결을 따라 찾습니다.

## 2.0.0 · NinjaStudy

연구 상담 라우터와 분야별 지도 스킬을 추가하고 문헌 등록과 검색을 독립 스킬로 분리했습니다. 기존 자료실과 원문 검증 규칙을 이어갑니다.

## 1.0.11

- Add `write-thesis` for choosing a first section and drafting thesis prose from existing research material.
- Use Curator's registered-source rules and missing-source handoff for drafts.

## 1.0.10

- Help users choose what to search for, understand a difficult source, or decide where to start a thesis.
- Keep direct search, reading, and drafting available on request.

## 1.0.9

- Guide users from meeting leads to full-text registration when they ask for a proposal or draft.
- Continue drafting parts that can proceed while missing sources are acquired and verified.

## 1.0.8

- Add web exploration for meetings and research ideation.
- Use verified Notion originals for evidence in proposals, drafts, and final texts. Keep discussion leads outside those documents until registration and readback.

## 1.0.7

- Limit research search, reading, and citations to evidence verified in registered Notion originals.
- Retain source links, edition, and passage locators across research revisions. Flag citations when the stored source changes or cannot be verified.

## 1.0.6

- Add separately callable skills for reference search, source reading, and thesis planning.
- Share the Notion library search rules with the existing Curator workflow.
- Validate each bundled skill entry and its cross-references when building the private ZIP.

## 1.0.1 — 2026-10-20

- Default authorized Notion additions to one dedicated worker agent per distinct work, including single-work requests when delegation is available.
- Dispatch concurrently within host capacity and refill free slots immediately; keep one-item manifests, checkpoints and main/raw ownership isolated.
- Share run-level authentication/schema discovery, reconcile duplicate ownership and uncertain creates, and retain per-work source preservation and persisted readback.
- Document coordinator handoffs for tools unavailable to a worker and the explicit fallback when the host has no delegation capability.

## 1.0.0 — 2026-10-07

- Package the existing Notion Reference Curator skill with its helper scripts and references.
- Add ChatGPT Chat / connected Notion app runtime selection and recovery/readback instructions.
- Preserve embedded PDF text first and GPT native visual transcription of affected pages.
- Declare the verified Notion app dependency and include a shared light/dark-background icon.
- Preserve paired academic and scrap destinations, original files, ratings and thumbnail requirements.
