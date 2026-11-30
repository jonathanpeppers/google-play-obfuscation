# Google Play obfuscation

Generate Android libraries with private methods that R8 can rename. These
libraries are intended to experiment with the obfuscation percentage reported
by Google Play. They contain no useful application code and do not improve
the security of your application. See [Results](#results) for the scores
that R8 reports. Their effect on the scores in Google Play has not been
verified.

Google reports separate optimization, obfuscation, and shrinking scores. Its
[Android vitals thresholds](https://developer.android.com/google/play/vitals#dex_code_optimization)
are 25% for each score for apps with more than 10 MB of uncompressed DEX code
and games with more than 50 MB. Google notes that low scores may affect store
visibility starting in February 2027.

The [R8 Configuration Analyzer documentation](https://developer.android.com/topic/performance/app-optimization/r8-configuration-analyzer#understand-report)
describes obfuscation for classes, methods, and fields. These libraries
contain only private methods. Keeping extra code may reduce the optimization
and shrinking scores.

## Generate

Install Python 3 and a JDK that supports `javac --release 8` (JDK 9 or later).
Set `JAVA_HOME` to the JDK directory, or put `javac` on `PATH`.

```shell
python generate.py
```

The command writes these files to `build/`:

| Library | Classes | Private methods |
|---|---:|---:|
| `obfuscation-padding-small.aar` | 10 | 1,000 |
| `obfuscation-padding-medium.aar` | 50 | 5,000 |
| `obfuscation-padding-large.aar` | 200 | 20,000 |

To generate only one size, pass `small`, `medium`, or `large`, for example:

```shell
python generate.py medium
```

## Use

Choose one `.aar` and include it in an Android app that uses R8. For example,
copy it into a .NET for Android application project. The Android SDK includes
the file automatically. Add this to the project file to disable C# bindings:

```xml
<ItemGroup>
  <AndroidLibrary Update="obfuscation-padding-medium.aar" Bind="false" />
</ItemGroup>
```

If default Android items are disabled, use `Include` instead of `Update`.
.NET MAUI projects disable default Android items, so they need `Include`.

Each library includes one consumer ProGuard rule:

```proguard
-keep,allowobfuscation class net.dot.obfuscationpadding.medium.** { *; }
```

The rule keeps the classes and methods from being removed while allowing
renaming. Other rules in the app can still prevent renaming. With
`AndroidR8ObfuscationMode=private-members`, class names remain unchanged but
the private methods can be renamed. Check the R8 mapping file for your build
and Google Play's report to see the effect. Google's
[DEX code optimization guide](https://developer.android.com/google/play/vitals/code-optimization)
also recommends running `android analyze yourapp.aab` to obtain the scores
reported by Android vitals. The retained code increases app size.

## Results

These scores come from `BUNDLE-METADATA/com.android.tools/r8.json` in the
`.aab` of Release builds of the `dotnet new android` and `dotnet new maui`
templates. The builds used .NET 11 (Android workload 37.2.31), R8 9.5.26, and
`AndroidLinkTool=r8`. Each score is 100 minus the matching `no...Percentage`
value in the file. Changes compare with the build that has no padding. Google
Play has not been used to verify these scores.

`dotnet new maui` (5.0 MB of DEX code):

| Padding | Obfuscation | Optimization | Shrinking | DEX size (bytes) |
|---|---:|---:|---:|---:|
| none | 28.07% | 62.49% | 65.21% | 5,166,348 |
| small | 29.32% (+1.25) | 61.38% (−1.11) | 64.05% (−1.16) | +35,560 |
| medium | 33.87% (+5.80) | 57.31% (−5.18) | 59.81% (−5.40) | +177,984 |
| large | 46.65% (+18.58) | 45.89% (−16.60) | 47.89% (−17.32) | +710,692 |

`dotnet new android` (373 KB of DEX code):

| Padding | Obfuscation | Optimization | Shrinking | DEX size (bytes) |
|---|---:|---:|---:|---:|
| none | 13.96% | 16.59% | 19.09% | 382,236 |
| small | 32.04% (+18.08) | 13.01% (−3.58) | 14.98% (−4.11) | +35,100 |
| medium | 62.57% (+48.61) | 6.99% (−9.60) | 8.05% (−11.04) | +172,428 |
| large | 85.07% (+71.11) | 2.56% (−14.03) | 2.94% (−16.15) | +687,264 |

The obfuscation score increases, and the optimization and shrinking scores
decrease by about the same amount. The change is smaller in apps with more DEX
code.
