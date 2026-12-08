# Development setup plan

Phase 00 requires only Git and Python to inspect and validate documentation. From the repository root, run `python scripts/verify_docs.py`. No app dependency installation or service startup is necessary now.

After Phase 01 authorization, pin Python, Node/package manager, JDK/Android toolchain, Xcode/Swift, Docker, PostgreSQL/PostGIS, and Redis versions. Windows supports the current documentation work; iOS builds require an appropriate macOS/Xcode environment.

Document one root-level workflow for web/API development, database migrations, native clients, and synthetic test fixtures. Keep local secrets outside Git and provide only redacted .env.example keys.

No nested project or replacement repository should be created. See [environment configuration](ENVIRONMENT_CONFIG.md), [Docker plan](DOCKER_SETUP.md), and [Phase 01](../management/PHASE_01.md).

## USB Android account test

Start Docker Desktop. With the local ignored environment files configured, run `scripts/connect_android_usb.ps1` after connecting and unlocking the phone. Build with `gradlew.bat --no-daemon -PtracebackApiBaseUrl=http://127.0.0.1:8001/ :app:assembleDebug`. This debug APK uses the local API through USB forwarding; it requires the PC and Docker services to remain available. Register with name, country-code phone, email and matching passwords of at least 12 characters. OTP is deferred for account signup/login, and phone-dependent protection remains gated on verification. The backend regression test `backend/tests/test_registration_no_otp.py` runs inside the API container against localhost port 8000 and removes its synthetic account.
