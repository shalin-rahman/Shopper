import java.util.Properties

plugins {
    id("com.android.application")
    id("kotlin-android")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

// The owner's signing key, described in ../key.properties (never committed). See shopper-mobile/README.md.
val keyPropertiesFile = rootProject.file("key.properties")
val keyProperties = Properties().apply {
    if (keyPropertiesFile.exists()) keyPropertiesFile.inputStream().use { load(it) }
}
val debugSigning = !keyPropertiesFile.exists() &&
    providers.environmentVariable("SHOPPER_DEBUG_SIGNING").orNull == "1"

fun releaseSigningProblem(): String? {
    if (debugSigning) return null
    if (!keyPropertiesFile.exists()) return "android/key.properties is missing"
    val missing = listOf("storeFile", "storePassword", "keyAlias", "keyPassword")
        .filter { keyProperties.getProperty(it).isNullOrBlank() }
    if (missing.isNotEmpty()) return "android/key.properties has no value for ${missing.joinToString()}"
    val store = rootProject.file(keyProperties.getProperty("storeFile"))
    return if (store.isFile) null else "the key file $store does not exist"
}

android {
    namespace = "com.shopper.shopper_mobile"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = JavaVersion.VERSION_17.toString()
    }

    defaultConfig {
        // Never change this: phones would see a different app, and unsynced sales would stay in the old one.
        applicationId = "com.shopper.shopper_mobile"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        create("release") {
            keyProperties.getProperty("storeFile")?.let { storeFile = rootProject.file(it) }
            storePassword = keyProperties.getProperty("storePassword")
            keyAlias = keyProperties.getProperty("keyAlias")
            keyPassword = keyProperties.getProperty("keyPassword")
        }
    }

    buildTypes {
        release {
            signingConfig = signingConfigs.getByName(if (debugSigning) "debug" else "release")
        }
    }
}

// Stop before anything is compiled. Debug builds and tests do not need the key.
gradle.taskGraph.whenReady {
    val packagesRelease = allTasks.any {
        it.project == project && it.name in setOf("packageRelease", "packageReleaseBundle", "signReleaseBundle")
    }
    val problem = if (packagesRelease) releaseSigningProblem() else null
    if (problem != null) {
        throw GradleException(
            "Release build stopped: $problem. See \"Release build\" in shopper-mobile/README.md. " +
                "To try a release build on your own phone, set SHOPPER_DEBUG_SIGNING=1; never give that APK to a shop.",
        )
    }
}

flutter {
    source = "../.."
}
