# Google Play requirements

Android libraries and NuGet packages with fields that no "keep rule" keeps. These
libraries are intended to experiment with the obfuscation, optimization, and
shrinking percentages reported by Google Play. They contain no useful
application code and do not improve the security of your application. See
[Results](#results) for the scores that R8 reports. Their effect on the scores
in Google Play has not been verified.

Google reports separate optimization, obfuscation, and shrinking scores. Its
[Android vitals thresholds](https://developer.android.com/google/play/vitals#dex_code_optimization)
are 25% for each score for apps with more than 10 MB of uncompressed DEX code
and games with more than 50 MB. Google notes that low scores may affect store
visibility starting in February 2027.

The [R8 Configuration Analyzer documentation](https://developer.android.com/topic/performance/app-optimization/r8-configuration-analyzer#understand-report)
describes obfuscation for classes, methods, and fields. R8 counts only the
classes, methods, and fields that remain after shrinking. Each item lowers a
score only if a keep rule prevents that action on the item.

Each library has one public class, `Padding`, with two public static methods.
The other classes each have 100 `static int` fields. `Padding.set(int)` copies
each field into the next field and then writes the first field.
`Padding.get()` reads the last field. Because each field is written and read,
R8 cannot remove it or replace it with a constant. Each field class also has a
static initializer, which stops R8 from merging the classes. Thus the classes
can use the same short field names after renaming, which makes the DEX code
smaller. The static initializers call `Padding.initialize(int)`, which updates
a field that `Padding.get()` reads, so R8 does not remove them. Only
`Padding.set(int)` and `Padding.get()` are kept. The keep rules allow R8 to
rename, optimize, and remove all other classes, methods, and fields, so they
increase all three scores.

## Use

Use only one size in an app. Larger sizes increase the scores more, but they
also add more DEX code. See [Results](#results).

| Size | NuGet package | Android library | Classes with fields | Fields |
|---|---|---|---:|---:|
| Small | `Peppers.GooglePlay.Requirements.Small` | `google-play-requirements-small.aar` | 10 | 1,000 |
| Medium | `Peppers.GooglePlay.Requirements.Medium` | `google-play-requirements-medium.aar` | 50 | 5,000 |
| Large | `Peppers.GooglePlay.Requirements.Large` | `google-play-requirements-large.aar` | 200 | 20,000 |

Each library also contains the `Padding` class.

### NuGet (.NET for Android and .NET MAUI)

Add one package to the application project:

```xml
<ItemGroup>
  <PackageReference Include="Peppers.GooglePlay.Requirements.Medium" Version="1.0.0" />
</ItemGroup>
```

The package contains the `.aar` file and a `.props` file. For Android target
frameworks, the `.props` file adds the `.aar` file as an `AndroidLibrary` item
with `Bind="false"`, so no C# bindings are made. Other target frameworks, such
as iOS in a .NET MAUI project, do not use the `.aar` file.

The `.nupkg` files are attached to each
[GitHub release](https://github.com/jonathanpeppers/google-play-requirements/releases).
To use a downloaded `.nupkg` file, add its folder as a package source in a
`NuGet.config` file.

### Gradle (native Android projects)

Download one `.aar` file from the latest GitHub release into the `libs` folder
of the application module:

```shell
curl -L -o app/libs/google-play-requirements-medium.aar \
  https://github.com/jonathanpeppers/google-play-requirements/releases/latest/download/google-play-requirements-medium.aar
```

Then add it as a dependency in `app/build.gradle.kts`:

```kotlin
dependencies {
    implementation(files("libs/google-play-requirements-medium.aar"))
}
```

Set `isMinifyEnabled = true` for the release build type, so that R8 runs. To
use a specific version, replace `latest/download` with `download/<tag>`, for
example `download/1.0.0`.

### .aar file in a .NET project

You can also copy one `.aar` file into a .NET for Android application project.
The Android SDK includes the file automatically. Add this to the project file
to disable C# bindings:

```xml
<ItemGroup>
  <AndroidLibrary Update="google-play-requirements-medium.aar" Bind="false" />
</ItemGroup>
```

If default Android items are disabled, use `Include` instead of `Update`.
.NET MAUI projects disable default Android items, so they need `Include`.

### Keep rule

Each library includes one consumer ProGuard rule:

```proguard
-keep class net.dot.googleplayrequirements.medium.Padding {
    public static void set(int);
    public static int get();
}
```

The rule keeps only the `Padding` class and its two methods. The app does not
need to call them. R8 keeps the fields because the kept methods use them, but
it can rename them. Other rules in the app can still prevent renaming or
optimization. With `AndroidR8ObfuscationMode=private-members` (the default),
class names remain unchanged but the fields are renamed. Check the R8 mapping
file for your build and Google Play's report to see the effect. Google's
[DEX code optimization guide](https://developer.android.com/google/play/vitals/code-optimization)
also recommends running `android analyze yourapp.aab` to obtain the scores
reported by Android vitals. The retained code increases app size.

## Build

Install the .NET 11 SDK and a JDK that supports `javac --release 8` (JDK 9 or
later). Set `JAVA_HOME` to the JDK directory, or put `javac` on `PATH`. You
can also set the `JavaSdkDirectory` MSBuild property.

Pack the project once for each size:

```shell
dotnet pack src/Peppers.GooglePlay.Requirements -p:RequirementsSize=Small
dotnet pack src/Peppers.GooglePlay.Requirements -p:RequirementsSize=Medium
dotnet pack src/Peppers.GooglePlay.Requirements -p:RequirementsSize=Large
```

`RequirementsSize` is `Medium` if you do not set it. The project uses the
[Microsoft.Build.NoTargets](https://github.com/microsoft/MSBuildSdks/tree/main/src/NoTargets)
SDK. Its MSBuild targets write the Java source files, compile them with
`javac`, and make the `.aar` file. The `.aar` and `.nupkg` files are written to
`artifacts/`.

The GitHub Actions workflow packs all three sizes and saves the `.nupkg` and
`.aar` files as build artifacts. To make a GitHub release, attach these files
to it.

The workflow also builds a Release `dotnet new android` app that references all
three packages, with `AndroidLinkTool=r8`. It does two checks:

- [apkdiff](https://www.nuget.org/packages/apkdiff) compares the `.apk` with
  `sizes/com.companyname.App-Signed.apkdesc`. The check fails if the `.apk`, or
  any file in it, gets larger or smaller by more than 1%.
- The check compares the `stats` in `BUNDLE-METADATA/com.android.tools/r8.json`
  from the `.aab` with `sizes/r8.json`. The check fails if any percentage
  changes.

If a change is expected, copy the new files from the `sizes` artifact into
`sizes/`.

## Results

These scores come from `BUNDLE-METADATA/com.android.tools/r8.json` in the
`.aab` of Release builds of the `dotnet new android` and `dotnet new maui`
templates. The builds used .NET 11 (Android workload 37.2.31), R8 9.5.26, and
`AndroidLinkTool=r8`. Each score is 100 minus the matching `no...Percentage`
value in the file. The DEX size is the total uncompressed size of the `.dex`
files in the `.aab`. Changes compare with the build that has no padding.
Google Play has not been used to verify these scores.

`dotnet new maui` (5.0 MB of DEX code):

| Padding | Obfuscation | Optimization | Shrinking | DEX size (bytes) |
|---|---:|---:|---:|---:|
| none | 28.07% | 62.49% | 65.21% | 5,166,348 |
| small | 29.34% (+1.27) | 63.14% (+0.65) | 65.83% (+0.62) | +20,536 |
| medium | 34.00% (+5.93) | 65.54% (+3.05) | 68.12% (+2.91) | +100,356 |
| large | 47.05% (+18.98) | 72.26% (+9.77) | 74.51% (+9.30) | +400,852 |

`dotnet new android` (373 KB of DEX code):

| Padding | Obfuscation | Optimization | Shrinking | DEX size (bytes) |
|---|---:|---:|---:|---:|
| none | 13.96% | 16.59% | 19.09% | 382,232 |
| small | 32.32% (+18.36) | 34.38% (+17.79) | 36.55% (+17.46) | +21,276 |
| medium | 63.31% (+49.35) | 64.42% (+47.83) | 66.03% (+46.94) | +100,604 |
| large | 86.01% (+72.05) | 86.41% (+69.82) | 87.61% (+68.52) | +397,096 |

All three scores increase. The change is smaller in apps with more DEX code.
