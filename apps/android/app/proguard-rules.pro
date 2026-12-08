# API payloads are parsed with org.json and require no reflective model adapters.
# Keep source names in release stack traces while still shrinking release code.
-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile
-keep class org.maplibre.** { *; }
-keep class com.google.android.gms.location.** { *; }
