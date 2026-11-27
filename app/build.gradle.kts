plugins { id("com.android.application") }

android {
    namespace = "com.personal.neonhudwatchface"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.personal.neonhudwatchface"
        minSdk = 33
        targetSdk = 34
        versionCode = 4
        versionName = "1.3"
    }
    // Chiave di firma fissa nel repository: gli aggiornamenti si installano senza disinstallare
    signingConfigs {
        getByName("debug") {
            storeFile = file("debug.keystore")
            storePassword = "android"
            keyAlias = "androiddebugkey"
            keyPassword = "android"
        }
    }
    buildTypes { release { isMinifyEnabled = false } }
}
