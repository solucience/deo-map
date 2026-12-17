# DEO MAP 한 원본, 세 가지 발표 형식

연구 내용은 GitHub의 `records/DM-xxx/map.json`에서만 고친다. 다른 플랫폼에 같은 글을 복사하지 않는다.

| 순서 | 형식 | 독자가 하는 일 |
| --- | --- | --- |
| 1. GitHub | 연구 질문, 근거, 반례, 내부 비판, 실행 코드 | 인용할 커밋과 주장의 한계 확인 |
| 2. Hugging Face | `SOLUCIENCE/deo-map` 누적 데이터셋 | 조건과 대조 사례를 검색해 자기 작업과 비교 |
| 3. Kaggle | 연구별 Python 노트북 | 고정 결과를 먼저 재현하고 조건을 직접 변경 |

두 파생본은 원본의 ID, 개정 번호, SHA-256과 고정 GitHub 주소로 연결된다. 노트북의 마지막에는 관련 [DEO Math Gauge 적용 안내](https://deomath.org/library/post-solution-research)가 있다. 아래 이름은 **게시 대상**이다. 공개 확인은 GitHub Actions 해당 실행의 요약에서 확인한다.

## 게시 전 확인

### 연구별 단독 공개

Actions → DEO MAP editions → Run workflow에서 main을 선택하고 아래 옵션 **하나만** 켠다. 전체 공개와 비공개 시험은 모두 끈다. 한 실행의 Kaggle 검증이 끝난 뒤 다음 연구를 실행한다. 누적 데이터셋 및 기존 자동화 설정은 바꾸지 않는다.

| 선택 | Hugging Face | Kaggle | 대조 행 |
| --- | --- | --- | ---: |
| `publish_dm001` | [DM-001](https://huggingface.co/datasets/SOLUCIENCE/deo-map-001) | [같은 개수, 다른 랭크](https://www.kaggle.com/code/solucience/deo-map-001-same-count-different-rank) | 3 |
| `publish_dm002` | [DM-002](https://huggingface.co/datasets/SOLUCIENCE/deo-map-002) | [같은 끝점, 다른 이력](https://www.kaggle.com/code/solucience/deo-map-002-same-endpoint-different-histories) | 8 |
| `publish_dm003` | [DM-003](https://huggingface.co/datasets/SOLUCIENCE/deo-map-003) | [체크포인트의 기억](https://www.kaggle.com/code/solucience/deo-map-003-what-must-a-checkpoint-remember) | 12 |

- 로컬 미리보기는 저장소 루트에서 `python -B -c "import sys; sys.path.insert(0, 'tools'); import build_public as b; b.write(b.build('DM-001'))"`로 생성한다. 괄호 안 ID를 대상에 맞춘다. `dist-public/hf`는 다음 빌드에서 교체되므로 새로 빌드한 대상만 사용한다.
- 토큰에 생성 권한이 없다면 소유자 계정으로 해당 단독 공개 데이터셋을 만들고 `dist-public/hf`의 네 파일만 올린 뒤 위 옵션을 실행한다. 기존 비공개 저장소의 공개 설정이나 인증 범위는 바꾸지 않는다.
- 공개 리비전의 네 파일을 비로그인으로 다시 받아 로컬 바이트와 대조한다. 그 대조와 산출물 지문이 맞아야 해당 Kaggle 노트북만 실행한다. 소유 목록을 확인한 뒤 기존 비공개 노트북은 변경하지 않는다. 완료 상태와 내려받은 셀을 대조한다.

### 누적판

Git 전체 이력이 있는 체크아웃에서 실행한다. 재현과 파일 생성은 표준 라이브러리만 필요하다. 전체 게시 검사는 별도 가상환경의 Python 3.13을 기준으로 한다.

```powershell
python -B tools/build_public.py
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tools/requirements-publish.txt
.\.venv\Scripts\python.exe -B -m unittest discover -s tools -p "test_*.py"
```

- `dist-public/hf/`: 데이터 카드와 MIT 고지, 연구별 `records.jsonl`, 대조별 `controls.jsonl`. 두 표는 `id`, `revision`, `map_sha256`으로 연결한다. 경로 수 관측은 `NOT_SCORED`로 남긴다.
- `dist-public/kaggle/DM-001/replay.ipynb`: 유리수와 3을 법으로 하는 체에서 같은 세 행의 랭크를 비교한다. 예제의 랭크는 3과 1이다. 레이블 하나를 중복시켜 다시 실행해 본다.
- `dist-public/kaggle/DM-002/replay.ipynb`: 끝점과 경로를 비교한다. 소수 3에서 끝점 1개, 직선 이력 3개, 회전 이력 9개다. 첫 좌표의 상위 자릿값을 고정한 마지막 셀에서 관측 시점을 `(2, 4)`에서 `(1, 4)`로 바꾸면 이력은 3개에서 1개가 된다.

- `dist-public/kaggle/DM-003/replay.ipynb`: 두 답을 저장하고 +2를 +6으로 바꾼다. 미등록 키 2개에 걸리는 5개 경로와 두 비트 직접 판독 결과를 대조한다. 마지막 셀의 대체 이동을 +3으로 바꿔 다시 실행할 수 있다.

출력은 덮어쓸 수 있는 미리보기이며 Git에 넣지 않는다. 외부 원고와 비공개 자료는 배포하지 않는다. 내부 검토 통과는 원 논문 전체의 증명 인증이나 외부 동료 심사가 아니다.

GitHub에만 공개할 때는 푸시의 마지막 커밋 메시지에 `[github-only]`를 넣는다. 해당 푸시에서는 검산·테스트·산출물 생성은 유지하고 다른 플랫폼에는 쓰지 않는다. 영구 제외 표시가 아니다. 이후 별도로 활성화한 게시 실행은 전체 누적 자료를 대상으로 한다.

## 최초 활성화

1. [워크플로](.github/workflows/publish-map.yml)를 검토하고 GitHub의 `main`에 반영한다. [Actions](https://github.com/solucience/deo-map/actions)에서 **DEO MAP editions → Run workflow**를 선택하고 두 옵션을 모두 끈 채 실행한다. 실행 결과의 `deo-map-editions-<커밋>` 파일을 검토한다. 이 단계에는 게시 토큰이 필요 없다.
2. 두 플랫폼에서 실제로 관리하는 사용자명이 모두 `solucience`인지 확인한다. Hugging Face의 `solucience/deo-map`과 Kaggle의 `solucience/deo-map-001-same-count-different-rank`, `solucience/deo-map-002-same-endpoint-different-histories`가 다른 프로젝트에 쓰이지 않는지 확인한다.
3. GitHub의 [Actions secrets](https://github.com/solucience/deo-map/settings/secrets/actions)에 `HF_TOKEN`과 `KAGGLE_API_TOKEN`을 등록한다. [Hugging Face 토큰](https://huggingface.co/settings/tokens)은 해당 데이터셋 쓰기 권한으로 제한한다. 새로 만들 권한이 없다면 공개 빈 데이터셋을 먼저 만든다. [Kaggle 설정](https://www.kaggle.com/settings)에서는 API Token을 사용한다. 토큰이나 `kaggle.json`은 Git, 채팅, 로그에 넣지 않는다. 게시 코드가 실행되는 main에 대한 변경 권한을 신뢰할 수 있는 관리자로 한정한다.
4. 비공개 실험은 **main → Run workflow → rehearsal만 선택**한다. 기존 비공개 데이터셋에만 쓰고, 같은 버전의 4개 파일을 인증해 다시 내려받아 비교한다. 일치하면 소유 목록에서 `solucience/deo-map-trial-dm-001-<해시>`와 `solucience/deo-map-trial-dm-002-<해시>`를 확인한다. 노트북 SHA-256 앞 12자 기준으로 새 시험만 비공개 실행하며 기존 시험 내용이 다르면 중단한다. 공개용 메타데이터는 임시 폴더에서만 바꾼다. GitHub 로그와 빌드 산출물은 공개될 수 있으므로 원본은 이미 공개된 수학 자료만 사용한다.
5. 공개 자동 게시를 시작할 때만 공개 데이터셋을 준비하고 [Actions variables](https://github.com/solucience/deo-map/settings/variables/actions)에 `DEO_PUBLISH` 값을 `enabled`로 설정한다. 기존 연구는 **main → Run workflow → publish만 선택**으로 처음 게시한다. 워크플로는 기존 데이터셋이나 노트북의 공개 범위를 바꾸지 않는다.
6. 이후 `records/**`, `critiques/DM-*.json`, `index.json`, `tools/replay*.py`의 main 푸시가 자동 게시 대상이다. 일반 소개글이나 게시기 자체만 수정한 경우에는 수동 실행한다. 중단하려면 변수를 제거한다. 진행 중인 실행은 Actions에서 별도로 취소한다.

## 게시 규칙과 복구

- 첫 단계에서 모든 연구의 재현, 내부 비판 PASS, 입력 파일과 생성 결과를 확인한다. 실행 도중 main이 앞서가면 이전 커밋을 다시 게시하지 말고 최신 main에서 실행한다.
- 두 비밀값이 모두 등록돼 있어야 한다. 각 게시 단계에는 해당 플랫폼의 토큰만 전달한다. Hugging Face는 4개 파일을 한 커밋으로 반영하고 비로그인 요청으로 공개 버전의 파일을 바이트 단위로 대조한다. 하나라도 다르면 Kaggle은 시작하지 않는다.
- 공개 실행은 Kaggle 단계에서도 Hugging Face를 다시 확인한다. 비공개 실행은 앞 단계에서 검증한 빌드의 해시를 비교해 두 토큰을 분리한다. 노트북은 연구 ID 순으로 실행한다. 기존 셀이 같으면 새 버전을 만들지 않고 실행 상태와 원격 셀을 확인한다. 실행 완료는 Kaggle API의 `COMPLETE`와 셀 일치 기준이며 검색 노출을 보장하지 않는다.
- 공개 파일이 아직 보이지 않거나 실행이 지연된 경우 먼저 원격 상태를 확인한다. 주소 충돌, 접근 거부, 비공개 자료, 예상 밖의 메타데이터는 자동 교체하지 않는다. 같은 셀이 이미 실패 상태라면 원인을 고치거나 Kaggle에서 재실행하고 확인한다. 이후 최신 main에서 수동 게시를 다시 실행한다. 앞 플랫폼의 성공은 뒤 단계 실패로 취소되지 않는다.
- 새로운 연구 유형은 기존 [형식](FORMAT.md), 카드와 비판 기록에 더해 `tools/check.py`의 검산, `tools/build_public.py`의 `EDITIONS`와 대조 표·노트북 작성 규칙, 기대 결과 테스트를 함께 추가한다. 등록되지 않은 실행 코드는 자동 게시하지 않는다. 이후 수정은 원본과 검토 기록에서 다시 시작한다.
