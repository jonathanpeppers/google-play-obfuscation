# Google Play obfuscation

Generate Android libraries with private members that R8 can rename. These
libraries are intended to experiment with the obfuscation percentage reported
by Google Play. They contain no useful application code and do not improve
the security of your application. Their effect on the reported percentage
has not been verified.

Google reports separate optimization, obfuscation, and shrinking scores. Its
[Android vitals thresholds](https://developer.android.com/google/play/vitals#dex_code_optimization)
are 25% for each score for apps with more than 10 MB of uncompressed DEX code
and games with more than 50 MB. Google notes that low scores may affect store
visibility starting in February 2027.

The [R8 Configuration Analyzer documentation](https://developer.android.com/topic/performance/app-optimization/r8-configuration-analyzer#understand-report)
describes obfuscation for classes, methods, and fields; it does not require
private fields. Keeping extra code may reduce the optimization and shrinking
scores.

## Generate

Install Python 3 and a JDK that supports `javac --release 8` (JDK 9 or later).
Set `JAVA_HOME` to the JDK directory, or put `javac` on `PATH`.

```shell
python generate.py
```

The command writes these files to `build/`:

| Library | Classes | Private methods | Private fields |
|---|---:|---:|---:|
| `obfuscation-padding-small.aar` | 10 | 1,000 | 200 |
| `obfuscation-padding-medium.aar` | 50 | 5,000 | 1,000 |
| `obfuscation-padding-large.aar` | 200 | 20,000 | 4,000 |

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

Each library includes one consumer ProGuard rule:

```proguard
-keep,allowobfuscation class net.dot.obfuscationpadding.medium.** { *; }
```

The rule keeps the classes and members from being removed while allowing
renaming. Other rules in the app can still prevent renaming. With
`AndroidR8ObfuscationMode=private-members`, class names remain unchanged but
the private members can be renamed. Check the R8 mapping file for your build
and Google Play's report to see the effect. Google's
[DEX code optimization guide](https://developer.android.com/google/play/vitals/code-optimization)
also recommends running `android analyze yourapp.aab` to obtain the scores
reported by Android vitals. The retained code increases app size.
