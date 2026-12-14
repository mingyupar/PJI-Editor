# A 단계 작업분 — 설치 및 검증
- index.html: 보관된 원본 기준 최소 변경. 원격 시작 커밋과 바이트 일치 미확인. 먼저 GitHub 원본을 내려받아 Git이 있으면 `git hash-object index.html`로 8cc282e39a69e46c5824afec4f0fcd3c18bc9acb와 대조. 불일치하면 덮어쓰지 말 것.
- FIXED_TESTS.md: 플랫폼 등록 원문 대조 전 검사 재현 초안.
- test_fixed.py: 합성 이미지 자동 생성, 10개 검사 실행. Windows PowerShell에서 `py -m pip install playwright pillow`, `py -m playwright install chromium`, `py test_fixed.py . TEST_RESULT_A.json`. Python 3 필요. 결과 파일은 실행 후 생성된다. 각 검사 독립 브라우저 컨텍스트. 실패 회차는 전체 실행 1회 단위 집계.
- ENV_BLOCKED_ATTEMPT.json: 컨테이너 브라우저 접근 정책으로 모든 페이지 진입이 막힌 실행 기록. 실제 앱의 PASS/FAIL로 인용하지 말 것. 검사 실행 시도 1회였으나 기능 판정 불가.
- HANDOFF_DRAFT.md: A 종료 커밋/실제 결과 확정 전 초안. 공개 GitHub에 올릴 최종 문서는 실제 값 반영 후 별도 확정.
- 소스 문법 및 입력 이력 코어 검증 통과. 통합 검증 미완료. B 단계는 아직 시작하지 않음.
