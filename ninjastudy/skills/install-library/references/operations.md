# Notion CLI 설치 호출 순서

아래 경로는 공개 Notion API 기준이다. CLI에서는 `ntn api v1/<경로>`를 쓴다. 예시의 환경변수나 꺾쇠 자리는 모두 이번 설치에서 읽은 실제 값으로 바꾼다. JSON 본문은 UTF-8 파일을 만들어 `-d @파일`로 건넨다. API 요청 형식은 `ntn api <경로> -X <메서드> --spec`으로 확인할 수 있다. [Notion의 보기 생성 문서](https://developers.notion.com/reference/create-view)

## 조회와 설치 범위

1. `ntn api v1/search "query=$library_title"`를 실행한다. 실제 페이지는 `object == "page"`이며 제목은 title 유형의 페이지 속성에 있다. 검색어가 일치해도 `data_source`가 응답될 수 있다. 결과가 여러 페이지면 `next_cursor`를 다음 요청 본문의 `start_cursor`로 보낸다. `GET v1/blocks/<page_id>/children`과 `GET v1/views`는 쿼리 매개변수 `start_cursor==<cursor>`로 이어간다.
2. `GET v1/pages/<root_id>`와 바로 아래 블록에서 `child_database` 및 `link_to_page`의 대상 DB ID를 읽고, `GET v1/databases/<db_id>`의 `data_sources`를 읽는다. 각 소스의 `GET v1/data_sources/<source_id>`로 제목·속성과 부모 DB를 확인한다. `ntn api v1/views "database_id==$db_id"`로 소유한 보기 ID를 모두 받은 뒤 `GET v1/views/<view_id>`의 `data_source_id`를 읽는다. 기존 설치에서 저자 목록 또는 스크랩 원문이 외부 소스이면 시작 페이지의 직접 링크가 가리키는 DB, 관계 대상 소스의 부모 DB, 역관계의 출발 소스가 서로 일치하는지 확인한다. 일치한 기존 DB와 링크를 보존한다.
3. 각 설치의 시작 페이지 ID와 별도로 역할별 `database_id`, `data_source_id`, 읽어 온 속성 ID와 보기 ID를 기록한다. 이후 실행에서 기록된 ID를 쓰기 전에 부모·속성·관계가 여전히 맞는지 확인한다. 같은 루트의 설치 작업은 한 번에 한 실행자만 수행한다. 응답을 잃었을 때는 이미 만들어진 대상부터 찾는다. 생성 성공 여부가 불분명한 채로 같은 쓰기를 반복하지 않는다.
4. 새 페이지는 `POST v1/pages`에서 지정 위치를 `parent`에, 이름을 `properties.title.title`에 넣어 만든다. 상위 페이지가 주어진 경우 `{"type":"page_id","page_id":"<parent_id>"}`를 사용한다. 최상위 설치를 요청했고 현재 연결이 허용하면 `{"type":"workspace","workspace":true}`를 쓴다. 상위 페이지가 필요한 연결이면 설치 가능한 상위 위치만 사용자에게 묻는다.
5. 새 설치에서는 명세에 적힌 순서로 여덟 DB를 만들고 모두에 같은 `parent.page_id = <root_id>`를 지정한다. 생성 직후 시작 페이지의 하위 블록에서 여덟 DB가 그 순서대로 `child_database`로 나타나고 실제 부모가 시작 페이지인지 검증한다. 기존 자료실의 직접 링크로 재사용한 외부 DB는 실제 위치와 관계를 그대로 보고한다.

## 기본 속성 만들기

누락된 역할마다 `POST v1/databases`로 빈 DB 하나와 초기 데이터 소스 하나를 만든다. `parent`와 `title`은 설치할 위치와 DB 제목이고, `initial_data_source.properties`는 명세의 관계·롤업을 제외한 속성이다. 새 소스의 제목 속성은 원래 이름으로 하나만 정의한다. 예를 들어 `"이름":{"type":"title","title":{}}`이다. 선택지 이름·색, 숫자 형식처럼 명세에 있는 설정도 함께 넣는다. DB의 `icon`, `is_inline`, `show_data_source_title`, 설명도 적용한다. 아이콘 문자열은 Notion의 emoji 객체로, 설명 문자열은 리치 텍스트로 변환한다. 소스의 `source_icon`도 따로 대조한다. DB와 소스 제목이 다르면 실제 응답을 읽고 소스 제목을 `PATCH v1/data_sources/<source_id>`로 맞춘다. 같은 PATCH에서 소스 아이콘을 실제 `source_icon`으로 맞출 수 있다. `source_description`처럼 응답에는 있으나 도구에서 별도 쓰기를 지원하지 않는 값은 생성 후 읽어 일치 여부를 확인한다.

새 이름만 같은 객체를 찾아 쓰기 전에 위치와 역할을 검사한다. 동일 역할·형태가 확인된 기존 DB는 보존한다. 빠진 속성은 `PATCH v1/data_sources/<source_id>`의 `properties`에 추가한다. 기존 속성의 기존 옵션도 유지한다. 보호 대상 문헌의 제목·파일·본문을 조회하여 DB 초기값을 만들지 않는다.

## 양방향 관계 다음에 롤업 만들기

명세의 논문↔저자, 논문↔원문, 논문↔번역, 논문↔읽기 노트, 스크랩↔스크랩 원문, 프로젝트 내부의 상위 EPIC↔하위 작업과 Blocked by↔Blocked를 쌍별로 한 번씩 만든다. 각 쌍에서 소스 양쪽의 `properties`를 먼저 읽는다. 관계 대상의 실제 데이터 소스 ID와 `dual_property.synced_property_id`를 기준으로 한 쌍인지 확인한다. 같은 이름인데 다른 대상으로 이어진 관계를 임의로 교체하지 않는다.

아래는 설치 중 얻은 ID로 논문 소스에 보낼 PATCH 본문의 모양이다. 명세의 관계 이름·방향에 맞춘다.

```json
{
  "properties": {
    "🥷 레퍼런스 원문": {
      "type": "relation",
      "relation": {
        "data_source_id": "<raw_reference_source_id>",
        "type": "dual_property",
        "dual_property": {"synced_property_name": "📗 메인 페이지"}
      }
    }
  }
}
```

양쪽 스키마를 다시 읽는다. Notion이 역방향 속성을 다른 이름으로 만들었다면 생성된 역방향 ID의 실제 속성을 찾고, 대상 이름에 충돌이 없을 때 대상 소스에 `{"properties":{"<actual_reciprocal_property_id>":{"name":"📗 메인 페이지"}}}`를 PATCH한다. 재개할 때 반대쪽 속성을 별도로 생성하지 않는다.

관계가 연결된 뒤 롤업을 적용한다. 기존 학술 원문 관계를 재사용할 때는 논문 데이터 소스에서 확인한 실제 속성명을 대상 롤업과 보기 열에 사용한다. 이전 테마와 현재 테마의 관계가 동시에 있으면 정리 방향을 확인한 뒤 작업한다. 각 롤업의 `relation_property_name`은 로컬 소스에 있고, `rollup_property_name`은 그 관계가 향하는 소스에 있어야 한다. 두 속성과 `function`을 지정해 PATCH하고 다시 읽어 검증한다. 이름 대신 속성 ID를 쓰는 경우 설치 대상의 실제 ID로 치환한다.

## 보기 연결과 재실행

보기마다 **보기 소유 DB**와 **그 보기가 읽는 데이터 소스**를 각각 고른다. 논문 자료실에 붙는 스크랩 보기의 소유 DB는 논문 자료실이고, 소스는 스크랩 자료실이다. 이 보기를 `POST v1/views`로 만들 때 보내는 기본 필드는 다음과 같다.

```json
{
  "database_id": "<paper_database_id>",
  "data_source_id": "<scrap_source_id>",
  "name": "스크랩 자료실",
  "type": "table"
}
```

명세의 `configuration`, 필터, 정렬, 빠른 필터를 적용한다. 보기의 속성 이름을 방금 읽은 **대상 데이터 소스**의 속성 ID로 해석해 구성의 `property_id`에 넣는다. 옵션·속성 등 설치별 ID가 필요한 필드도 같은 방식으로 치환한다. 보기 목록에서 소유 DB·소스·이름·유형이 일치하면 해당 보기 ID를 재사용한다. 기존 사용자 보기의 설정이 다르면 차이를 보고한다. 수정이 허용된 설치에서는 지원하는 설정을 해당 보기의 PATCH로 맞춘다. 보기 탭을 새로 만들 때는 명세 순서로 생성하고 필요한 경우 `position`으로 위치를 지정한다.

DB를 새로 만들면 Notion이 기본 보기를 만들 수 있다. 유형과 소스가 맞으면 그 보기에 명세상 이름·설정을 부여한다. 신규 DB의 기본 표가 목표 갤러리와 다르면 먼저 목표 보기를 만들어 읽어 확인한 뒤, 이번 설치에서 생긴 미사용 기본 보기 ID만 정리한다. 기존 DB의 다른 보기와 동명의 다른 소스는 삭제하지 않는다. 삭제 권한이 없으면 실제로 남은 기본 보기를 보고한다.

## 결과 확인

각 역할의 속성과 선택지, 양방향 관계의 대상 ID와 짝 속성 ID, 롤업의 두 속성과 함수, 각 보기의 소유 DB·대상 소스·이름·유형·표시 설정을 명세와 비교한다. 설정은 API가 저장한 정규화된 값으로 비교한다. 명세의 `portability_notes`에 기록된 원본 전용 표시 열 등은 비교 범위를 설명할 때 따로 적는다. 다른 워크스페이스에서 발급한 원래 UUID는 비교 대상에 포함하지 않는다. 새 소스가 비었는지는 `POST v1/data_sources/<source_id>/query`에 `{"page_size":1}`을 보내 `results`를 검사한다. 설치를 읽기 전용으로 다시 계획해 추가할 리소스가 0개인지 확인한다.

Codex에서는 설치의 실제 ID로 다음 두 읽기 작업을 실행할 수 있다. 플러그인의 `skills` 폴더를 작업 디렉터리로 잡고 `$library_root_id`, `$bindings_file`에 현재 시작 페이지 ID와 임시 JSON 파일 경로를 둔다.

```sh
python3 register-reference/scripts/library.py --include-projects --root-page "$library_root_id" > "$bindings_file"
python3 install-library/scripts/verify_library.py --bindings "$bindings_file"
```

시작 페이지의 이름이나 아이콘을 바꾼 설치에는 `--root-title`과 `--root-icon`을 준다. 새 설치를 검증할 때는 `--empty`로 여덟 DB의 빈 상태, 시작 페이지에 놓인 DB의 순서, 추가 페이지·DB·링크가 없는지를 검사한다. 원래 사용 중이던 자료실에는 추가 사용자 설정을 허용하는 `--allow-extras`를 사용할 수 있다. 종료 상태와 차이 목록을 확인한다.

도구가 원래의 설정을 읽거나 쓸 수 없다면 그 필드와 리소스를 명시한다. 접근 권한을 확인할 수 없는 경우와, 권한은 있지만 설정을 지원하지 않는 경우를 구분한다. 설치한 페이지 하나의 링크를 반환하고, 기존 문헌이나 원본 워크스페이스 링크를 배포용 설치 메모에 넣지 않는다.

## 프로젝트의 이식 가능한 설정

프로젝트의 상태는 status 유형이다. 명세의 groups.options는 그룹별 선택지 이름이다. 연결 도구의 상태 생성 문법에 맞춰 설정하고 그룹별 선택지와 기본값을 다시 읽는다. 일반 선택 속성으로 임의 대체하지 않는다. 상위 EPIC과 Blocked by는 각각 프로젝트 자신의 데이터 소스로 연결하고 자동 생성된 역관계의 ID로 하위 작업과 Blocked를 지정한다.

표의 group_by.property_name과 quick_filters 키는 프로젝트의 상태 속성을, date_property_name과 정렬은 일정 속성을 가리킨다. API에 보낼 때 설치 대상의 속성 ID로 바꾼다. 논문 자료실의 프로젝트 표는 host가 papers, source가 projects이므로 열과 그룹 ID도 projects에서 찾는다. 연결 탭을 포함한 네 보기의 소스가 같아야 한다. 타임라인의 화면 중심 시각은 복사하지 않는다.

새 프로젝트를 만들 때 상태의 `status.options`에 명세 순서대로 name과 color를 보낸다. 생성 후 소스를 다시 읽고 이름별 옵션 ID를 구한다. 그룹이 다르면 `PATCH v1/data_sources/<source_id>`에서 `properties.상태.status.options`에 여섯 항목을 모두 `{"id":"<현지 옵션 ID>","group":"<그룹 이름>"}` 형태로 보낸다. 시작 전은 To-do, 중단됨·진행 중은 In progress, 취소됨·실패·완료는 Complete에 속한다. groups 배열만 보내면 성공 응답이어도 무시될 수 있다. 저장 후 각 그룹의 option_ids를 이름으로 되돌려 비교한다. 기존 사용자의 상태 구성을 임의로 변경하지 않는다.
