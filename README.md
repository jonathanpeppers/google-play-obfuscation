# Google Play obfuscation

Generate Android libraries with fields that no keep rule keeps. These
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

## Generate

Install Python 3 and a JDK that supports `javac --release 8` (JDK 9 or later).
Set `JAVA_HOME` to the JDK directory, or put `javac` on `PATH`.

```shell
python generate.py
```

The command writes these files to `build/`:

| Library | Classes with fields | Fields |
|---|---:|---:|
| `obfuscation-padding-small.aar` | 10 | 1,000 |
| `obfuscation-padding-medium.aar` | 50 | 5,000 |
| `obfuscation-padding-large.aar` | 200 | 20,000 |

Each library also contains the `Padding` class.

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
-keep class net.dot.obfuscationpadding.medium.Padding {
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
