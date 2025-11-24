"""
Deployment Handlers

Implements:
- generate_ci_cd_pipeline: Generate CI/CD YAML for GitHub/GitLab/Bitbucket/Azure
- configure_platform_specific: Configure Android/iOS/Web platform settings
"""

import json
import subprocess
import yaml
from typing import Dict, Any, List, Optional
from pathlib import Path

from fmemvid.memvid_integration import register_flutter_tool


class DeploymentHandler:
    """Handler for deployment tools"""

    def __init__(self):
        self.memvid_cli = Path("/Users/kckc/Desktop/fmemvid/memvid") / "bin" / "memvid"

    def _search_memvid(self, query: str, collection: str = "flutter-patterns", top_k: int = 1) -> Optional[str]:
        """Search Memvid for inspiration"""
        try:
            if not self.memvid_cli.exists():
                return None

            result = subprocess.run(
                [str(self.memvid_cli), "query", collection, query, "--top-k", str(top_k)],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                data = json.loads(result.stdout)
                if data.get("results"):
                    return data["results"][0]
        except Exception as e:
            print(f"Memvid search error: {e}")

        return None

    async def generate_ci_cd_pipeline(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate CI/CD pipeline configuration for multiple platforms"""
        platforms = args.get("platforms", ["android", "ios", "web"])
        ci_provider = args.get("ciProvider", "github")
        include_tests = args.get("includeTests", False)
        deployment_targets = args.get("deploymentTargets", [])

        # Validate CI provider
        valid_providers = ["github", "gitlab", "bitbucket", "azure"]
        if ci_provider not in valid_providers:
            return {
                "success": False,
                "error": f"Invalid CI provider. Must be one of: {', '.join(valid_providers)}"
            }

        # Search Memvid for CI/CD patterns
        inspiration = self._search_memvid(f"CI/CD {ci_provider} Flutter {' '.join(platforms)}")

        pipeline_config = {}
        yaml_content = ""

        if ci_provider == "github":
            pipeline_config = self._generate_github_actions(platforms, include_tests, deployment_targets)
        elif ci_provider == "gitlab":
            pipeline_config = self._generate_gitlab_ci(platforms, include_tests, deployment_targets)
        elif ci_provider == "bitbucket":
            pipeline_config = self._generate_bitbucket_pipelines(platforms, include_tests, deployment_targets)
        elif ci_provider == "azure":
            pipeline_config = self._generate_azure_pipelines(platforms, include_tests, deployment_targets)

        yaml_content = yaml.dump(pipeline_config, default_flow_style=False, sort_keys=False)

        # Add inspiration comment if found
        if inspiration:
            yaml_content = f"# INSPIRATION FOUND from Memvid:\n# {inspiration[:200]}...\n\n{yaml_content}"

        return {
            "success": True,
            "yaml": yaml_content,
            "config": pipeline_config,
            "ci_provider": ci_provider,
            "platforms": platforms,
            "include_tests": include_tests,
            "deployment_targets": deployment_targets,
            "inspiration_found": bool(inspiration)
        }

    def _generate_github_actions(self, platforms: List[str], include_tests: bool, deployment_targets: List[str]) -> Dict:
        """Generate GitHub Actions workflow"""
        config = {
            "name": "Flutter CI/CD",
            "on": {
                "push": {
                    "branches": ["main", "develop"]
                },
                "pull_request": {
                    "branches": ["main"]
                }
            },
            "jobs": {}
        }

        # Add test job if requested
        if include_tests:
            config["jobs"]["test"] = {
                "runs-on": "ubuntu-latest",
                "steps": [
                    {"uses": "actions/checkout@v3"},
                    {
                        "uses": "subosito/flutter-action@v2",
                        "with": {"flutter-version": "stable"}
                    },
                    {"name": "Install dependencies", "run": "flutter pub get"},
                    {"name": "Run tests", "run": "flutter test --coverage"},
                    {
                        "name": "Upload coverage",
                        "uses": "codecov/codecov-action@v3",
                        "with": {"file": "./coverage/lcov.info"}
                    }
                ]
            }

        # Add platform-specific build jobs
        for platform in platforms:
            job_name = f"build-{platform}"

            if platform == "android":
                config["jobs"][job_name] = {
                    "runs-on": "ubuntu-latest",
                    "steps": [
                        {"uses": "actions/checkout@v3"},
                        {
                            "uses": "actions/setup-java@v3",
                            "with": {
                                "distribution": "temurin",
                                "java-version": "17"
                            }
                        },
                        {
                            "uses": "subosito/flutter-action@v2",
                            "with": {"flutter-version": "stable"}
                        },
                        {"name": "Install dependencies", "run": "flutter pub get"},
                        {"name": "Build APK", "run": "flutter build apk --release"},
                        {"name": "Build AAB", "run": "flutter build appbundle --release"},
                        {
                            "name": "Upload APK",
                            "uses": "actions/upload-artifact@v3",
                            "with": {
                                "name": "android-apk",
                                "path": "build/app/outputs/flutter-apk/app-release.apk"
                            }
                        }
                    ]
                }

            elif platform == "ios":
                config["jobs"][job_name] = {
                    "runs-on": "macos-latest",
                    "steps": [
                        {"uses": "actions/checkout@v3"},
                        {
                            "uses": "subosito/flutter-action@v2",
                            "with": {"flutter-version": "stable"}
                        },
                        {"name": "Install dependencies", "run": "flutter pub get"},
                        {"name": "Build iOS", "run": "flutter build ios --release --no-codesign"},
                        {
                            "name": "Create IPA",
                            "run": "mkdir -p Payload\ncp -r build/ios/iphoneos/Runner.app Payload/\nzip -r app.ipa Payload"
                        },
                        {
                            "name": "Upload IPA",
                            "uses": "actions/upload-artifact@v3",
                            "with": {
                                "name": "ios-ipa",
                                "path": "app.ipa"
                            }
                        }
                    ]
                }

            elif platform == "web":
                steps = [
                    {"uses": "actions/checkout@v3"},
                    {
                        "uses": "subosito/flutter-action@v2",
                        "with": {"flutter-version": "stable"}
                    },
                    {"name": "Install dependencies", "run": "flutter pub get"},
                    {"name": "Build web", "run": "flutter build web --release"},
                    {
                        "name": "Upload web build",
                        "uses": "actions/upload-artifact@v3",
                        "with": {
                            "name": "web-build",
                            "path": "build/web"
                        }
                    }
                ]

                # Add deployment step for web
                if "github-pages" in deployment_targets:
                    steps.append({
                        "name": "Deploy to GitHub Pages",
                        "uses": "peaceiris/actions-gh-pages@v3",
                        "if": "github.ref == 'refs/heads/main'",
                        "with": {
                            "github_token": "${{ secrets.GITHUB_TOKEN }}",
                            "publish_dir": "./build/web"
                        }
                    })

                config["jobs"][job_name] = {
                    "runs-on": "ubuntu-latest",
                    "steps": steps
                }

            elif platform == "windows":
                config["jobs"][job_name] = {
                    "runs-on": "windows-latest",
                    "steps": [
                        {"uses": "actions/checkout@v3"},
                        {
                            "uses": "subosito/flutter-action@v2",
                            "with": {"flutter-version": "stable"}
                        },
                        {"name": "Install dependencies", "run": "flutter pub get"},
                        {"name": "Build Windows", "run": "flutter build windows --release"},
                        {
                            "name": "Upload Windows build",
                            "uses": "actions/upload-artifact@v3",
                            "with": {
                                "name": "windows-build",
                                "path": "build/windows/x64/runner/Release"
                            }
                        }
                    ]
                }

            elif platform == "macos":
                config["jobs"][job_name] = {
                    "runs-on": "macos-latest",
                    "steps": [
                        {"uses": "actions/checkout@v3"},
                        {
                            "uses": "subosito/flutter-action@v2",
                            "with": {"flutter-version": "stable"}
                        },
                        {"name": "Install dependencies", "run": "flutter pub get"},
                        {"name": "Build macOS", "run": "flutter build macos --release"},
                        {
                            "name": "Upload macOS build",
                            "uses": "actions/upload-artifact@v3",
                            "with": {
                                "name": "macos-build",
                                "path": "build/macos/Build/Products/Release"
                            }
                        }
                    ]
                }

            elif platform == "linux":
                config["jobs"][job_name] = {
                    "runs-on": "ubuntu-latest",
                    "steps": [
                        {"uses": "actions/checkout@v3"},
                        {"name": "Install Linux dependencies", "run": "sudo apt-get update && sudo apt-get install -y clang cmake ninja-build pkg-config libgtk-3-dev"},
                        {
                            "uses": "subosito/flutter-action@v2",
                            "with": {"flutter-version": "stable"}
                        },
                        {"name": "Install dependencies", "run": "flutter pub get"},
                        {"name": "Build Linux", "run": "flutter build linux --release"},
                        {
                            "name": "Upload Linux build",
                            "uses": "actions/upload-artifact@v3",
                            "with": {
                                "name": "linux-build",
                                "path": "build/linux/x64/release/bundle"
                            }
                        }
                    ]
                }

        return config

    def _generate_gitlab_ci(self, platforms: List[str], include_tests: bool, deployment_targets: List[str]) -> Dict:
        """Generate GitLab CI configuration"""
        config = {
            "image": "cirrusci/flutter:stable",
            "stages": [],
            "variables": {
                "FLUTTER_VERSION": "stable"
            }
        }

        if include_tests:
            config["stages"].append("test")

        config["stages"].append("build")

        if deployment_targets:
            config["stages"].append("deploy")

        # Test job
        if include_tests:
            config["test"] = {
                "stage": "test",
                "script": [
                    "flutter pub get",
                    "flutter test --coverage"
                ],
                "artifacts": {
                    "paths": ["coverage/"],
                    "expire_in": "1 week"
                }
            }

        # Build jobs for each platform
        for platform in platforms:
            if platform == "android":
                config["build:android"] = {
                    "stage": "build",
                    "script": [
                        "flutter pub get",
                        "flutter build apk --release",
                        "flutter build appbundle --release"
                    ],
                    "artifacts": {
                        "paths": [
                            "build/app/outputs/flutter-apk/app-release.apk",
                            "build/app/outputs/bundle/release/app-release.aab"
                        ],
                        "expire_in": "1 week"
                    }
                }

            elif platform == "ios":
                config["build:ios"] = {
                    "stage": "build",
                    "tags": ["macos"],
                    "script": [
                        "flutter pub get",
                        "flutter build ios --release --no-codesign"
                    ],
                    "artifacts": {
                        "paths": ["build/ios/iphoneos/"],
                        "expire_in": "1 week"
                    }
                }

            elif platform == "web":
                config["build:web"] = {
                    "stage": "build",
                    "script": [
                        "flutter pub get",
                        "flutter build web --release"
                    ],
                    "artifacts": {
                        "paths": ["build/web/"],
                        "expire_in": "1 week"
                    }
                }

                if "gitlab-pages" in deployment_targets:
                    config["pages"] = {
                        "stage": "deploy",
                        "script": [
                            "cp -r build/web public"
                        ],
                        "artifacts": {
                            "paths": ["public/"]
                        },
                        "only": ["main"]
                    }

        return config

    def _generate_bitbucket_pipelines(self, platforms: List[str], include_tests: bool, deployment_targets: List[str]) -> Dict:
        """Generate Bitbucket Pipelines configuration"""
        config = {
            "image": "cirrusci/flutter:stable",
            "pipelines": {
                "default": []
            }
        }

        # Test step
        if include_tests:
            config["pipelines"]["default"].append({
                "step": {
                    "name": "Test",
                    "caches": ["flutter"],
                    "script": [
                        "flutter pub get",
                        "flutter test"
                    ]
                }
            })

        # Build steps for each platform
        for platform in platforms:
            if platform == "android":
                config["pipelines"]["default"].append({
                    "step": {
                        "name": "Build Android",
                        "caches": ["flutter"],
                        "script": [
                            "flutter pub get",
                            "flutter build apk --release"
                        ],
                        "artifacts": [
                            "build/app/outputs/flutter-apk/app-release.apk"
                        ]
                    }
                })

            elif platform == "web":
                config["pipelines"]["default"].append({
                    "step": {
                        "name": "Build Web",
                        "caches": ["flutter"],
                        "script": [
                            "flutter pub get",
                            "flutter build web --release"
                        ],
                        "artifacts": [
                            "build/web/**"
                        ]
                    }
                })

        # Add cache definitions
        config["definitions"] = {
            "caches": {
                "flutter": "$HOME/.pub-cache"
            }
        }

        return config

    def _generate_azure_pipelines(self, platforms: List[str], include_tests: bool, deployment_targets: List[str]) -> Dict:
        """Generate Azure Pipelines configuration"""
        config = {
            "trigger": {
                "branches": {
                    "include": ["main", "develop"]
                }
            },
            "pool": {
                "vmImage": "ubuntu-latest"
            },
            "variables": {
                "flutterVersion": "stable"
            },
            "stages": []
        }

        # Test stage
        if include_tests:
            config["stages"].append({
                "stage": "Test",
                "jobs": [{
                    "job": "Test",
                    "steps": [
                        {
                            "task": "FlutterInstall@0",
                            "inputs": {
                                "mode": "auto",
                                "channel": "$(flutterVersion)"
                            }
                        },
                        {
                            "task": "FlutterCommand@0",
                            "inputs": {
                                "arguments": "pub get"
                            }
                        },
                        {
                            "task": "FlutterCommand@0",
                            "inputs": {
                                "arguments": "test --coverage"
                            }
                        }
                    ]
                }]
            })

        # Build stages for each platform
        build_jobs = []

        for platform in platforms:
            if platform == "android":
                build_jobs.append({
                    "job": "BuildAndroid",
                    "pool": {"vmImage": "ubuntu-latest"},
                    "steps": [
                        {
                            "task": "FlutterInstall@0",
                            "inputs": {
                                "mode": "auto",
                                "channel": "$(flutterVersion)"
                            }
                        },
                        {
                            "task": "FlutterCommand@0",
                            "inputs": {"arguments": "pub get"}
                        },
                        {
                            "task": "FlutterBuild@0",
                            "inputs": {
                                "target": "apk",
                                "buildFlavour": "release"
                            }
                        },
                        {
                            "task": "PublishBuildArtifacts@1",
                            "inputs": {
                                "pathtoPublish": "build/app/outputs/flutter-apk",
                                "artifactName": "android"
                            }
                        }
                    ]
                })

            elif platform == "ios":
                build_jobs.append({
                    "job": "BuildIOS",
                    "pool": {"vmImage": "macos-latest"},
                    "steps": [
                        {
                            "task": "FlutterInstall@0",
                            "inputs": {
                                "mode": "auto",
                                "channel": "$(flutterVersion)"
                            }
                        },
                        {
                            "task": "FlutterCommand@0",
                            "inputs": {"arguments": "pub get"}
                        },
                        {
                            "task": "FlutterBuild@0",
                            "inputs": {
                                "target": "ios",
                                "buildFlavour": "release",
                                "iosCodesign": False
                            }
                        },
                        {
                            "task": "PublishBuildArtifacts@1",
                            "inputs": {
                                "pathtoPublish": "build/ios/iphoneos",
                                "artifactName": "ios"
                            }
                        }
                    ]
                })

            elif platform == "web":
                build_jobs.append({
                    "job": "BuildWeb",
                    "steps": [
                        {
                            "task": "FlutterInstall@0",
                            "inputs": {
                                "mode": "auto",
                                "channel": "$(flutterVersion)"
                            }
                        },
                        {
                            "task": "FlutterCommand@0",
                            "inputs": {"arguments": "pub get"}
                        },
                        {
                            "task": "FlutterBuild@0",
                            "inputs": {"target": "web"}
                        },
                        {
                            "task": "PublishBuildArtifacts@1",
                            "inputs": {
                                "pathtoPublish": "build/web",
                                "artifactName": "web"
                            }
                        }
                    ]
                })

        if build_jobs:
            config["stages"].append({
                "stage": "Build",
                "jobs": build_jobs
            })

        return config

    async def configure_platform_specific(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Configure platform-specific settings for iOS/Android/Web"""
        platform = args.get("platform", "android")
        app_name = args.get("appName", "MyApp")
        bundle_id = args.get("bundleId")
        min_sdk_version = args.get("minSdkVersion")
        permissions = args.get("permissions", [])

        # Validate platform
        valid_platforms = ["ios", "android", "web", "windows", "macos", "linux"]
        if platform not in valid_platforms:
            return {
                "success": False,
                "error": f"Invalid platform. Must be one of: {', '.join(valid_platforms)}"
            }

        # Search Memvid for platform configuration patterns
        inspiration = self._search_memvid(f"{platform} platform configuration {app_name}")

        config_content = ""
        file_path = ""

        if platform == "android":
            config_content, file_path = self._generate_android_config(
                app_name, bundle_id, min_sdk_version, permissions
            )

        elif platform == "ios":
            config_content, file_path = self._generate_ios_config(
                app_name, bundle_id, permissions
            )

        elif platform == "web":
            config_content, file_path = self._generate_web_config(
                app_name, bundle_id
            )

        elif platform == "windows":
            config_content, file_path = self._generate_windows_config(
                app_name
            )

        elif platform == "macos":
            config_content, file_path = self._generate_macos_config(
                app_name, bundle_id, permissions
            )

        elif platform == "linux":
            config_content, file_path = self._generate_linux_config(
                app_name
            )

        # Add inspiration comment if found
        if inspiration:
            config_content = f"<!-- INSPIRATION FOUND from Memvid:\n{inspiration[:200]}...\n-->\n\n{config_content}"

        return {
            "success": True,
            "config": config_content,
            "file_path": file_path,
            "platform": platform,
            "app_name": app_name,
            "bundle_id": bundle_id or f"com.example.{app_name.lower()}",
            "permissions": permissions,
            "inspiration_found": bool(inspiration)
        }

    def _generate_android_config(self, app_name: str, bundle_id: Optional[str],
                                  min_sdk_version: Optional[str], permissions: List[str]) -> tuple:
        """Generate Android configuration"""
        bundle_id = bundle_id or f"com.example.{app_name.lower()}"
        min_sdk = min_sdk_version or "21"

        # Generate permission strings
        permission_entries = []
        for perm in permissions:
            permission_entries.append(f'    <uses-permission android:name="android.permission.{perm}" />')

        permissions_xml = "\n".join(permission_entries) if permission_entries else ""

        manifest = f'''<!-- Android Manifest Configuration -->
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application
        android:label="{app_name}"
        android:name="${{applicationName}}"
        android:icon="@mipmap/ic_launcher">

        <!-- Permissions -->
{permissions_xml}

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleTop"
            android:theme="@style/LaunchTheme"
            android:configChanges="orientation|keyboardHidden|keyboard|screenSize|smallestScreenSize|locale|layoutDirection|fontScale|screenLayout|density|uiMode"
            android:hardwareAccelerated="true"
            android:windowSoftInputMode="adjustResize">
            <meta-data
                android:name="io.flutter.embedding.android.NormalTheme"
                android:resource="@style/NormalTheme"
            />
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>
    </application>

    <!-- Queries for URL launching -->
    <queries>
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="https" />
        </intent>
    </queries>
</manifest>

<!-- build.gradle configuration -->
android {{
    compileSdkVersion 34

    defaultConfig {{
        applicationId "{bundle_id}"
        minSdkVersion {min_sdk}
        targetSdkVersion 34
        versionCode 1
        versionName "1.0.0"
    }}

    buildTypes {{
        release {{
            signingConfig signingConfigs.release
            minifyEnabled true
            proguardFiles getDefaultProguardFile('proguard-android.txt'), 'proguard-rules.pro'
        }}
    }}
}}'''

        return manifest, "android/app/src/main/AndroidManifest.xml"

    def _generate_ios_config(self, app_name: str, bundle_id: Optional[str],
                             permissions: List[str]) -> tuple:
        """Generate iOS configuration"""
        bundle_id = bundle_id or f"com.example.{app_name.lower()}"

        # Generate permission entries
        permission_entries = []
        if "CAMERA" in permissions:
            permission_entries.append('''    <key>NSCameraUsageDescription</key>
    <string>This app needs camera access to take pictures</string>''')
        if "PHOTO_LIBRARY" in permissions:
            permission_entries.append('''    <key>NSPhotoLibraryUsageDescription</key>
    <string>This app needs photo library access to select images</string>''')
        if "MICROPHONE" in permissions:
            permission_entries.append('''    <key>NSMicrophoneUsageDescription</key>
    <string>This app needs microphone access to record audio</string>''')
        if "LOCATION" in permissions:
            permission_entries.append('''    <key>NSLocationWhenInUseUsageDescription</key>
    <string>This app needs location access to provide location-based features</string>''')
        if "CONTACTS" in permissions:
            permission_entries.append('''    <key>NSContactsUsageDescription</key>
    <string>This app needs contacts access to sync your contacts</string>''')
        if "CALENDAR" in permissions:
            permission_entries.append('''    <key>NSCalendarsUsageDescription</key>
    <string>This app needs calendar access to manage events</string>''')

        permissions_plist = "\n".join(permission_entries) if permission_entries else ""

        plist = f'''<!-- iOS Info.plist Configuration -->
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key>
    <string>$(DEVELOPMENT_LANGUAGE)</string>
    <key>CFBundleDisplayName</key>
    <string>{app_name}</string>
    <key>CFBundleExecutable</key>
    <string>$(EXECUTABLE_NAME)</string>
    <key>CFBundleIdentifier</key>
    <string>{bundle_id}</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleName</key>
    <string>{app_name}</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>CFBundleSignature</key>
    <string>????</string>
    <key>CFBundleVersion</key>
    <string>1</string>
    <key>LSRequiresIPhoneOS</key>
    <true/>

    <!-- Permissions -->
{permissions_plist}

    <key>UILaunchStoryboardName</key>
    <string>LaunchScreen</string>
    <key>UIMainStoryboardFile</key>
    <string>Main</string>
    <key>UISupportedInterfaceOrientations</key>
    <array>
        <string>UIInterfaceOrientationPortrait</string>
        <string>UIInterfaceOrientationLandscapeLeft</string>
        <string>UIInterfaceOrientationLandscapeRight</string>
    </array>
    <key>UIViewControllerBasedStatusBarAppearance</key>
    <false/>
</dict>
</plist>'''

        return plist, "ios/Runner/Info.plist"

    def _generate_web_config(self, app_name: str, bundle_id: Optional[str]) -> tuple:
        """Generate web configuration"""
        config = f'''<!DOCTYPE html>
<html>
<head>
  <base href="/">
  <meta charset="UTF-8">
  <meta content="IE=Edge" http-equiv="X-UA-Compatible">
  <meta name="description" content="{app_name}">

  <!-- iOS meta tags & icons -->
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-status-bar-style" content="black">
  <meta name="apple-mobile-web-app-title" content="{app_name}">
  <link rel="apple-touch-icon" href="icons/Icon-192.png">

  <!-- Favicon -->
  <link rel="icon" type="image/png" href="favicon.png"/>

  <title>{app_name}</title>
  <link rel="manifest" href="manifest.json">

  <script>
    // The value below is injected by flutter build, do not touch.
    var serviceWorkerVersion = null;
  </script>
  <script src="flutter.js" defer></script>
</head>
<body>
  <script>
    window.addEventListener('load', function(ev) {{
      // Download main.dart.js
      _flutter.loader.loadEntrypoint({{
        serviceWorker: {{
          serviceWorkerVersion: serviceWorkerVersion,
        }},
        onEntrypointLoaded: function(engineInitializer) {{
          engineInitializer.initializeEngine().then(function(appRunner) {{
            appRunner.runApp();
          }});
        }}
      }});
    }});
  </script>
</body>
</html>

<!-- manifest.json -->
{{
    "name": "{app_name}",
    "short_name": "{app_name}",
    "start_url": ".",
    "display": "standalone",
    "background_color": "#0175C2",
    "theme_color": "#0175C2",
    "description": "{app_name}",
    "orientation": "portrait-primary",
    "prefer_related_applications": false,
    "icons": [
        {{
            "src": "icons/Icon-192.png",
            "sizes": "192x192",
            "type": "image/png"
        }},
        {{
            "src": "icons/Icon-512.png",
            "sizes": "512x512",
            "type": "image/png"
        }}
    ]
}}'''

        return config, "web/index.html"

    def _generate_windows_config(self, app_name: str) -> tuple:
        """Generate Windows configuration"""
        config = f'''# Windows CMakeLists.txt Configuration
cmake_minimum_required(VERSION 3.14)
project({app_name.lower()} LANGUAGES CXX)

set(BINARY_NAME "{app_name.lower()}")
set(CMAKE_INSTALL_RPATH "$ORIGIN/lib")

# Configure executable properties
add_executable(${{BINARY_NAME}} WIN32
  "flutter/generated_plugin_registrant.cc"
  "runner/flutter_window.cpp"
  "runner/main.cpp"
  "runner/utils.cpp"
  "runner/win32_window.cpp"
  "${{FLUTTER_MANAGED_DIR}}/generated_plugin_registrant.cc"
)

# Apply standard settings
apply_standard_settings(${{BINARY_NAME}})

# Add Flutter library
target_link_libraries(${{BINARY_NAME}} PRIVATE flutter flutter_wrapper_app)

# Set product version
set_target_properties(${{BINARY_NAME}} PROPERTIES
  OUTPUT_NAME "{app_name}"
)

# Install bundle
install(TARGETS ${{BINARY_NAME}} RUNTIME DESTINATION "${{CMAKE_INSTALL_PREFIX}}"
  COMPONENT Runtime)

install(FILES "${{FLUTTER_ICU_DATA_FILE}}" DESTINATION "${{CMAKE_INSTALL_PREFIX}}"
  COMPONENT Runtime)

install(FILES "${{FLUTTER_LIBRARY}}" DESTINATION "${{CMAKE_INSTALL_PREFIX}}"
  COMPONENT Runtime)'''

        return config, "windows/CMakeLists.txt"

    def _generate_macos_config(self, app_name: str, bundle_id: Optional[str],
                               permissions: List[str]) -> tuple:
        """Generate macOS configuration"""
        bundle_id = bundle_id or f"com.example.{app_name.lower()}"

        # Generate entitlements based on permissions
        entitlements = []
        if "NETWORK" in permissions or not permissions:
            entitlements.append('''    <key>com.apple.security.network.client</key>
    <true/>''')
        if "CAMERA" in permissions:
            entitlements.append('''    <key>com.apple.security.device.camera</key>
    <true/>''')
        if "MICROPHONE" in permissions:
            entitlements.append('''    <key>com.apple.security.device.microphone</key>
    <true/>''')
        if "LOCATION" in permissions:
            entitlements.append('''    <key>com.apple.security.personal-information.location</key>
    <true/>''')

        entitlements_str = "\n".join(entitlements)

        config = f'''<!-- macOS Info.plist Configuration -->
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key>
    <string>$(DEVELOPMENT_LANGUAGE)</string>
    <key>CFBundleDisplayName</key>
    <string>{app_name}</string>
    <key>CFBundleExecutable</key>
    <string>$(EXECUTABLE_NAME)</string>
    <key>CFBundleIdentifier</key>
    <string>{bundle_id}</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleName</key>
    <string>{app_name}</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>CFBundleVersion</key>
    <string>1</string>
    <key>LSMinimumSystemVersion</key>
    <string>$(MACOSX_DEPLOYMENT_TARGET)</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>NSMainStoryboardFile</key>
    <string>Main</string>
    <key>NSPrincipalClass</key>
    <string>NSApplication</string>
</dict>
</plist>

<!-- Entitlements (Release.entitlements) -->
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>com.apple.security.app-sandbox</key>
    <true/>
{entitlements_str}
</dict>
</plist>'''

        return config, "macos/Runner/Info.plist"

    def _generate_linux_config(self, app_name: str) -> tuple:
        """Generate Linux configuration"""
        config = f'''# Linux CMakeLists.txt Configuration
cmake_minimum_required(VERSION 3.10)
project({app_name.lower()} LANGUAGES CXX)

set(BINARY_NAME "{app_name.lower()}")
set(APPLICATION_ID "com.example.{app_name.lower()}")

# Configure build
cmake_policy(SET CMP0063 NEW)

set(CMAKE_INSTALL_RPATH "$ORIGIN/lib")

# Locate Flutter library
find_package(PkgConfig REQUIRED)
pkg_check_modules(GTK REQUIRED IMPORTED_TARGET gtk+-3.0)

add_definitions(-DAPPLICATION_ID="${{APPLICATION_ID}}")

# Add executable
add_executable(${{BINARY_NAME}}
  "main.cc"
  "my_application.cc"
  "${{FLUTTER_MANAGED_DIR}}/generated_plugin_registrant.cc"
)

# Apply target properties
apply_standard_settings(${{BINARY_NAME}})
target_link_libraries(${{BINARY_NAME}} PRIVATE flutter)
target_link_libraries(${{BINARY_NAME}} PRIVATE PkgConfig::GTK)

# Set target properties
set_target_properties(${{BINARY_NAME}} PROPERTIES
  OUTPUT_NAME "{app_name.lower()}"
)

# Install
install(TARGETS ${{BINARY_NAME}} RUNTIME DESTINATION "${{CMAKE_INSTALL_PREFIX}}/bin"
  COMPONENT Runtime)

# Desktop file
install(FILES "${{CMAKE_CURRENT_SOURCE_DIR}}/flutter/{app_name.lower()}.desktop"
  DESTINATION "${{CMAKE_INSTALL_PREFIX}}/share/applications"
  COMPONENT Runtime)

# Icon
install(FILES "${{CMAKE_CURRENT_SOURCE_DIR}}/flutter/icons/icon.png"
  DESTINATION "${{CMAKE_INSTALL_PREFIX}}/share/icons/hicolor/512x512/apps"
  RENAME "{app_name.lower()}.png"
  COMPONENT Runtime)'''

        return config, "linux/CMakeLists.txt"


# Create handler instance
handler = DeploymentHandler()

# Register tools
register_flutter_tool(
    tool_id="generate_ci_cd_pipeline",
    handler=handler.generate_ci_cd_pipeline,
    category="Deployment",
    description="Generate CI/CD pipeline configuration for GitHub Actions, GitLab CI, Bitbucket Pipelines, or Azure Pipelines",
    params_schema={
        "type": "object",
        "properties": {
            "platforms": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Target platforms (android, ios, web, windows, macos, linux)"
            },
            "ciProvider": {
                "type": "string",
                "enum": ["github", "gitlab", "bitbucket", "azure"],
                "description": "CI/CD provider"
            },
            "includeTests": {
                "type": "boolean",
                "description": "Include test stage in pipeline"
            },
            "deploymentTargets": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Deployment targets (github-pages, gitlab-pages, etc.)"
            }
        },
        "required": ["platforms", "ciProvider"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)

register_flutter_tool(
    tool_id="configure_platform_specific",
    handler=handler.configure_platform_specific,
    category="Deployment",
    description="Configure platform-specific settings for iOS, Android, Web, Windows, macOS, or Linux",
    params_schema={
        "type": "object",
        "properties": {
            "platform": {
                "type": "string",
                "enum": ["ios", "android", "web", "windows", "macos", "linux"],
                "description": "Target platform"
            },
            "appName": {
                "type": "string",
                "description": "Application name"
            },
            "bundleId": {
                "type": "string",
                "description": "Bundle identifier (e.g., com.example.myapp)"
            },
            "minSdkVersion": {
                "type": "string",
                "description": "Minimum SDK version (Android only)"
            },
            "permissions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Required permissions (CAMERA, LOCATION, MICROPHONE, etc.)"
            }
        },
        "required": ["platform", "appName"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)
