plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
}

val developmentApiBaseUrl = providers.gradleProperty("tracebackDevelopmentApiBaseUrl")
    .orElse(providers.gradleProperty("tracebackApiBaseUrl"))
    .orElse(providers.environmentVariable("TRACEBACK_DEVELOPMENT_API_BASE_URL"))
    .orElse("http://10.0.2.2:8001/") // Emulator-only development fallback.
    .get()
val stagingApiBaseUrl = providers.gradleProperty("tracebackStagingApiBaseUrl")
    .orElse(providers.environmentVariable("TRACEBACK_STAGING_API_BASE_URL"))
    .orNull
val qaApiBaseUrl = providers.gradleProperty("tracebackQaApiBaseUrl")
    .orElse(providers.environmentVariable("TRACEBACK_QA_API_BASE_URL"))
    .orElse("http://localhost:8102/")
    .get()
val productionApiBaseUrl = providers.gradleProperty("tracebackProductionApiBaseUrl")
    .orElse(providers.gradleProperty("tracebackReleaseApiBaseUrl"))
    .orElse(providers.environmentVariable("TRACEBACK_PRODUCTION_API_BASE_URL"))
    .orElse(providers.environmentVariable("TRACEBACK_RELEASE_API_BASE_URL"))
    .orNull

android {
    namespace = "ai.traceback.android"
    compileSdk = 36
    testBuildType = "qa"

    defaultConfig {
        applicationId = "ai.traceback.android"
        minSdk = 24
        targetSdk = 36
        versionCode = 2
        versionName = "0.6.1"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        buildConfigField("String", "API_BASE_URL", "\"$developmentApiBaseUrl\"")
        buildConfigField("String", "APP_ENVIRONMENT", "\"development\"")
    }
    buildTypes {
        getByName("debug") {
            buildConfigField("String", "API_BASE_URL", "\"$developmentApiBaseUrl\"")
        }
        create("staging") {
            initWith(getByName("debug"))
            applicationIdSuffix = ".staging"
            isDebuggable = false
            buildConfigField("String", "API_BASE_URL", "\"${stagingApiBaseUrl ?: "https://staging-api.traceback.invalid/"}\"")
            buildConfigField("String", "APP_ENVIRONMENT", "\"staging\"")
        }
        create("qa") {
            initWith(getByName("debug"))
            applicationIdSuffix = ".qa"
            isDebuggable = true
            buildConfigField("String", "API_BASE_URL", "\"$qaApiBaseUrl\"")
            buildConfigField("String", "APP_ENVIRONMENT", "\"local-qa\"")
        }
        getByName("release") {
            val configured = productionApiBaseUrl?.takeIf { it.isNotBlank() }
            buildConfigField("String", "API_BASE_URL", "\"${configured ?: "https://api.traceback.invalid/"}\"")
            buildConfigField("String", "APP_ENVIRONMENT", "\"production\"")
            isDebuggable = false
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }
    buildFeatures { compose = true; buildConfig = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    testOptions { unitTests.isReturnDefaultValues = true; unitTests.isIncludeAndroidResources = true }
    packaging { resources.excludes += "/META-INF/{AL2.0,LGPL2.1}" }
    sourceSets.getByName("main").java.srcDir(rootProject.layout.projectDirectory.dir("identity"))
}

// Do not create a release artifact that silently targets the emulator or a
// placeholder host. Signing credentials remain local release-pipeline inputs.
tasks.configureEach {
    if (name.equals("assembleQa", ignoreCase = true)) {
        doFirst {
            require(qaApiBaseUrl.matches(Regex("http://(localhost|127\\.0\\.0\\.1):8102/?"))) {
                "The local QA APK may target only http://localhost:8102/ (or loopback 127.0.0.1:8102). Do not build it against staging or production."
            }
        }
    }
    if (name.contains("staging", ignoreCase = true) && name.startsWith("assemble", ignoreCase = true)) {
        doFirst {
            require(!stagingApiBaseUrl.isNullOrBlank() && stagingApiBaseUrl.startsWith("https://", ignoreCase = true) && !stagingApiBaseUrl.contains(".invalid")) {
                "Set TRACEBACK_STAGING_API_BASE_URL to the approved HTTPS staging API origin before building staging."
            }
        }
    }
    if (name.contains("release", ignoreCase = true)) {
        doFirst {
            require(!productionApiBaseUrl.isNullOrBlank()) {
                "Set TRACEBACK_PRODUCTION_API_BASE_URL (or -PtracebackProductionApiBaseUrl) to the approved HTTPS API origin before building a release."
            }
            require(productionApiBaseUrl.startsWith("https://", ignoreCase = true) && !productionApiBaseUrl.contains(".invalid")) {
                "The release API origin must use HTTPS."
            }
            require(!providers.gradleProperty("tracebackEnableDevelopmentOtp").orNull.equals("true", true)) {
                "Development OTP cannot be enabled in production builds."
            }
        }
    }
}

dependencies {
    // Keep this buildable with the installed Android 36 SDK.
    val composeBom = platform("androidx.compose:compose-bom:2025.12.00")
    implementation(composeBom)
    androidTestImplementation(composeBom)

    implementation("androidx.core:core-ktx:1.17.0")
    implementation("androidx.activity:activity-compose:1.12.2")
    implementation("androidx.biometric:biometric:1.1.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.10.0")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.10.0")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.navigation:navigation-compose:2.9.6")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
    implementation("com.squareup.okhttp3:okhttp:5.3.0")
    implementation("com.google.android.gms:play-services-location:21.4.0")
    implementation("androidx.work:work-runtime-ktx:2.11.2")
    implementation("org.maplibre.gl:android-sdk:11.8.0")

    testImplementation("junit:junit:4.13.2")
    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.10.2")
    androidTestImplementation("androidx.test.ext:junit:1.3.0")
    androidTestImplementation("androidx.test.espresso:espresso-core:3.7.0")
    androidTestImplementation("androidx.compose.ui:ui-test-junit4")
    androidTestImplementation("androidx.test.uiautomator:uiautomator:2.3.0")
    debugImplementation("androidx.compose.ui:ui-tooling")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
}
