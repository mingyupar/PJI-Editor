# T05 인수인계서 — A → B
1. 목표: PJI-Editor의 기존 디자인과 기능을 유지하며 Undo/Redo, 편집 이력 복원 및 연속 조작의 안정성을 개선한다. 공통 상한 60분/15회, 고정 검사 10개는 FIXED_TESTS.md 원문을 사용한다.
2. 현재 상태: A 시작 commit https://github.com/mingyupar/PJI-Editor/commit/722136c346380ae5d1ce799b791577233cc50b1d; A 종료/B 시작 commit https://github.com/mingyupar/PJI-Editor/commit/a4afc41462baa8495670e340bd4c85bab260002e. A는 no-op 동작 및 드래그 이력 처리를 수정했다. index.html SHA-256 718e6dc20c54f9fe51c94e06c870ed5556c79a929ff572338126f6a599f7a7ae. 원격 시작 파일의 바이트 동일성 학생 실행 결과 PASS: baseline matches. 종료 원격 commit은 학생이 제공했으며 AI가 원격 파일을 직접 검증하지 못했다.
3. 실행 명령: 새 폴더에 `git clone https://github.com/mingyupar/PJI-Editor.git`, `cd PJI-Editor`, `git checkout --detach a4afc41462baa8495670e340bd4c85bab260002e`. `python -m http.server 8000` 실행 후 http://localhost:8000/index.html 접속 또는 index.html 직접 열기. 보조 `node test_history_unit.js`; 고정 자동 검사(선택) `python -m pip install playwright pillow`, `python -m playwright install chromium`, `python test_fixed.py . TEST_RESULT_B.json`. 고정 수동 검사도 동일 원문 사용.
4. 통과 검사: 학생 수동 검사 T01~T10 각 PASS, 총 10/10, 오류 회차 0회(학생이 전 항목 통과 및 실패 회차 없음 확인 후 확정하는 값). A 보조 단위 검사 12/12, JS 문법 통과; 여기서 Chromium 고정 검사는 정책상 미실행. A 실제 시간 30분(학생 보고), 요청 7회(현재 대화 집계). 종료 시 실제 값이 달라지면 플랫폼과 이 문서에 동일하게 반영한다.
5. 남은 문제: 이미지 포함 상태에서 apply(next)가 await decode(next.image) 하므로 Undo/Redo 연속 클릭 시 현재 상태 변경 전에 다음 핸들러가 실행될 수 있다. 현재 핸들러는 복원 전에 스택을 pop/push하므로 디코딩 실패 시에도 이력이 손실될 위험이 있다.
6. 다음 작업: B는 비동기 이미지 상태 복원과 Undo/Redo 스택 전환을 직렬화/원자화하고 실패 시 기존 상태·스택을 유지하도록 실제 수정한다. 이미지 업로드 후 문구 A→B→C를 각각 확정하고 Undo 두 번을 빠르게 요청, Redo 두 번을 요청하여 B→A→B→C 순서 검증. 실패 경로도 보조 검사하고 고정 검사 10개는 변경 없이 다시 수행한다. 누락 컨텍스트가 있으면 기록한다.
7. 변경 금지 범위: FIXED_TESTS.md 및 test_fixed.py 기준·입력·기대값 변경/삭제/완화 금지. 기존 디자인·핵심 기능 유지. 원본 A 커밋 변경 금지. 60분/15회 상한 유지. 확인되지 않은 결과 PASS 금지.

공통 최초 요청 원문(두 모델 동일):
기존 T03 과제 결과물인 PJI-Editor 이미지·텍스트 합성 도구를 개선한다.

기존 디자인과 핵심 기능을 유지하면서 실행 취소(Undo), 다시 실행(Redo), 편집 이력 복원 및 연속 조작의 안정성을 개선한다.

사전에 확정한 고정 검사 10개를 동일한 기준으로 수행하며, 검사 항목의 삭제, 조건 완화, 기대 결과 변경을 금지한다.

작업 시간은 최대 60분, 요청 횟수는 최대 15회로 제한한다.

작업 과정에서 변경 사항, 실제 작업 시간, 요청 횟수, 오류 발생 회차, 검사 통과 수, 미해결 문제 및 재현 방법을 기록한다.

기존 기능의 정상 동작을 유지하고, 실제로 검증하지 않은 항목은 통과 처리하지 않는다. 최종 결과는 재현 가능한 소스 코드와 검증 기록으로 제공한다.
