# PJI-Editor — T05 재시작 A 작업분

## 1. 기준과 적용
- 시작 커밋: https://github.com/mingyupar/PJI-Editor/commit/722136c346380ae5d1ce799b791577233cc50b1d
- 시간/요청 상한: 각각 60분/15회. 최초 요청은 아래 원문. 고정 검사 10개는 FIXED_TESTS.md 참조.
- 기준 소스는 이전에 제공한 GitHub 업로드 ZIP 안 index.html. 원격 파일 일치 여부는 AI 실행 환경에서 확인하지 못했으나 학생이 START_CHECK.cmd를 실행한 결과 PASS: baseline matches 화면을 제공했다.
- 기준 index.html SHA-256: `f9cad80f408850759bdd99dfc16287622ec7758d3e22b0ace156248258ec3cdf`
- 수정 index.html SHA-256: `718e6dc20c54f9fe51c94e06c870ed5556c79a929ff572338126f6a599f7a7ae`
- Windows PowerShell: `Get-FileHash .\index.html -Algorithm SHA256` (다운로드한 원본 폴더에서 실행; GitHub 업로드 패키지와 혼동하지 말 것).

## 2. 실제 A 변경 사항
- 같은 배경·이미지 상태 재선택, 중앙 정렬 값 재적용 등 상태가 동일한 동작은 이력 추가/Redo 삭제하지 않음.
- 캔버스 및 다이얼 드래그를 하나의 이력 단위로 묶고, 이동 없이 종료하거나 원래 값으로 돌아오는 경우 이력 미추가. pointerup/cancel/lostpointercapture에서 종료.
- 다른 편집 및 Undo/Redo 전에 진행 중인 제스처를 확정. 다른 포인터와 버튼 입력 제외. 단순 마우스 이동으로 좌표가 바뀌던 문제 수정.
- 기존 디자인/배경 이미지/비율/다운로드/템플릿 기능 유지(코드 변경 범위 기준, 실제 브라우저 회귀 검증 필요).
- B에 남긴 기능: 이미지 포함 스냅샷의 비동기 복원 경합과 실패 시 스택 원자성. A에서 해당 부분을 의도적으로 미수정.

## 3. 실행/검증
- 일반 사용: 저장소 루트의 index.html을 브라우저로 열거나 GitHub Pages에서 실행. FIXED_TESTS.md의 10개를 각각 새로고침 후 수동 검사.
- 보조 단위 검사: `node test_history_unit.js` (Node 설치된 환경). 실제 소스의 이력 코어/Undo·Redo 핸들러를 추출하여 DOM·복원 모의 환경에서 실행.
- 브라우저 자동 검사(선택): `python -m pip install playwright pillow`, `python -m playwright install chromium`, `python test_fixed.py . TEST_RESULT_A.json`. Python과 Chromium 설치된 환경에서 실행. Windows에서 `python`이 작동하지 않으면 수동 검사만 사용. 실제 화면의 글자 정상 표시 여부를 별도로 확인. B도 동일한 검사 파일 사용.
- A 결과: JS 문법 PASS, 보조 단위 검사 12/12 PASS. Chromium 접근 정책으로 고정 검사 미실행. 학생은 수동 검사 완료를 알림. TEST_RESULT_A.json은 학생이 10개 모두 통과하고 실패 회차가 없음을 확인한 경우에만 사용할 수 있는 조건부 기록이다. 실제 시간·요청 수 및 종료 commit은 인수인계서에서 확정한다.
- A 종료 commit을 업로드 후 고정하고 해당 URL과 정확한 최종 인계문을 기록. 인계문은 종료 커밋을 포함하므로 별도 문서로 전달.

## 4. 두 모델 공통 최초 요청 (원문)
기존 T03 과제 결과물인 PJI-Editor 이미지·텍스트 합성 도구를 개선한다.

기존 디자인과 핵심 기능을 유지하면서 실행 취소(Undo), 다시 실행(Redo), 편집 이력 복원 및 연속 조작의 안정성을 개선한다.

사전에 확정한 고정 검사 10개를 동일한 기준으로 수행하며, 검사 항목의 삭제, 조건 완화, 기대 결과 변경을 금지한다.

작업 시간은 최대 60분, 요청 횟수는 최대 15회로 제한한다.

작업 과정에서 변경 사항, 실제 작업 시간, 요청 횟수, 오류 발생 회차, 검사 통과 수, 미해결 문제 및 재현 방법을 기록한다.

기존 기능의 정상 동작을 유지하고, 실제로 검증하지 않은 항목은 통과 처리하지 않는다. 최종 결과는 재현 가능한 소스 코드와 검증 기록으로 제공한다.
