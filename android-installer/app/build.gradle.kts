plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}
fun safeProperty(key: String, regex: String): String {
    val value = providers.gradleProperty(key).orNull.orEmpty()
    require(value.isEmpty() || value.matches(Regex(regex))) { "Invalid public build pin: $key" }
    return "\"" + value + "\""
}
val v4Bridge = providers.gradleProperty("lunaCatalogBridgeQa").orNull
require(v4Bridge == null || v4Bridge == "true") { "Use -PlunaCatalogBridgeQa=true for the isolated bridge." }
android {
    namespace = "org.luna.installer"
    compileSdk = 35
    defaultConfig {
        applicationId = "org.luna.installer"
        minSdk = 30
        targetSdk = 35
        versionCode = if (v4Bridge == "true") 5 else 4
        versionName = if (v4Bridge == "true") "1.1.3-bridge-qa" else "1.1.2"
        buildConfigField("boolean", "CATALOG_V4_BRIDGE", (v4Bridge == "true").toString())
        buildConfigField("String", "MANIFEST_SPKI", safeProperty("lunaManifestSpki", "[A-Za-z0-9+/=]{200,3000}"))
        buildConfigField("String", "QA_SPKI", "\"\"")
        buildConfigField("String", "QA_CERT", "\"\"")
    }
    buildTypes {
        debug {
            buildConfigField("String", "QA_SPKI", safeProperty("lunaQaManifestSpki", "[A-Za-z0-9+/=]{200,3000}"))
            buildConfigField("String", "QA_CERT", safeProperty("lunaQaApkCertSha256", "[0-9a-f]{64}"))
        }
        release { isMinifyEnabled = false }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { compose = true; buildConfig = true }
}
dependencies {
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.compose.material3:material3:1.3.2")
    implementation("androidx.compose.ui:ui-tooling-preview:1.7.8")
    implementation("androidx.work:work-runtime-ktx:2.10.0")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20250107")
}
