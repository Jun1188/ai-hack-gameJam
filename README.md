# ai-hack-gameJam

## 2026.11월 5~6 게임인재원 AI 해커톤(게임잼) 단기 협업을 위한 저장소다.  



## 원론적인 PR의 작업 흐름은 main -> dev/ -> 하위 브랜치 (ex. feature/)  



#### main 브랜치를 안정화 버전으로 한다.  

#### dev/ 브랜치는 프로토타입, 불안정화, 신기능 구현 중인 버전이다.  

##### 그외 브랜치도 dev/에 준하며, 브렌치 이름에 브랜치 분기  의도를 적었다.

##### 특히 feature/은 미세 기능 구현, codex/는 ai 주도 개발 브랜치다.

## 실행 및 API 설정

Windows 빌드의 `Cafe.exe`를 실행한다. 처음 실행하면 설정에서 Gemini/OpenAI/호환 API의 모델 이름과 키를 등록하거나 로컬 모델을 선택할 수 있다. 키는 현재 게임 실행에만 보관하며 저장소·빌드에 포함하지 않는다. 게임 도중에는 Esc → 옵션에서도 모델을 바꿀 수 있다. API 연결 오류가 있으면 로컬 추론 또는 준비된 응답을 사용한다.

## Windows 배포 빌드 확인

Unity 6000.6.8f1 (원본 프로젝트 버전)에서 `ai-hack-test` 프로젝트를 연다. `LocalInference/`에는 검증된 manifest.json, model.gguf 및 engine/ 전체가 있어야 한다. 누락된 로컬 모델은 Windows에서 `python tools/prepare-cafe-local.py`로 내려받아 로컬 답변 테스트와 해시 검증을 마친 뒤 빌드한다. 공식 Qwen Q4_K_M의 고정 리비전과 공식 llama.cpp 엔진을 사용한다. 기존 API 키 리소스 파일은 빌드에서 제외한다. 배포 ZIP은 빌드 폴더만 압축하고 `python tools/verify-cafe-build.py <zip>`으로 파일·SHA256 및 중복 누락 여부를 확인한다. 모델 설정 검사는 Unity 배치 모드의 `CafeSim.Editor.CafeReleaseChecks.TestSettings`, Windows 빌드는 `CAFE_BUILD_OUTPUT`을 지정하고 `CafeSim.Editor.CafeReleaseChecks.BuildWindows`로 실행할 수 있다.
