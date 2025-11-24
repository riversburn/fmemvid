"""
Project Analysis Handler for fmemvid
1 tool for analyzing Flutter project structure and patterns
"""

import os
import json
import re
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime
import logging

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)


class ProjectAnalysisHandler:
    """Handler for project analysis tools"""

    async def analyze_project(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze existing Flutter project structure and patterns"""
        project_path = args.get('projectPath')
        extract_patterns = args.get('extractPatterns', True)
        analyze_dependencies = args.get('analyzeDependencies', True)
        check_best_practices = args.get('checkBestPractices', True)
        save_to_memvid = args.get('saveToMemvid', False)
        query_memvid = args.get('queryMemvid', False)

        if not project_path or not Path(project_path).exists():
            return {'success': False, 'error': 'Project path not found'}

        analysis = {
            'project_path': project_path,
            'analyzed_at': datetime.utcnow().isoformat(),
            'structure': {},
            'patterns': [],
            'dependencies': {},
            'best_practices': {},
            'statistics': {}
        }

        project_root = Path(project_path)

        # Analyze project structure
        analysis['structure'] = self._analyze_structure(project_root)
        analysis['statistics'] = self._calculate_statistics(project_root)

        # Extract patterns
        if extract_patterns:
            analysis['patterns'] = self._extract_patterns(project_root)

        # Analyze dependencies
        if analyze_dependencies:
            analysis['dependencies'] = self._analyze_dependencies(project_root)

        # Check best practices
        if check_best_practices:
            analysis['best_practices'] = self._check_best_practices(project_root)

        # Calculate overall health score
        analysis['health_score'] = self._calculate_health_score(analysis)

        return {
            'success': True,
            'analysis': analysis
        }

    def _analyze_structure(self, root: Path) -> Dict[str, Any]:
        """Analyze project directory structure"""
        structure = {
            'has_lib': (root / 'lib').exists(),
            'has_test': (root / 'test').exists(),
            'has_pubspec': (root / 'pubspec.yaml').exists(),
            'has_readme': (root / 'README.md').exists(),
            'directories': [],
            'architecture': 'unknown'
        }

        lib_path = root / 'lib'
        if lib_path.exists():
            dirs = [d.name for d in lib_path.iterdir() if d.is_dir()]
            structure['directories'] = dirs

            # Detect architecture pattern
            if 'screens' in dirs and 'widgets' in dirs:
                structure['architecture'] = 'feature-based'
            elif 'presentation' in dirs and 'domain' in dirs and 'data' in dirs:
                structure['architecture'] = 'clean-architecture'
            elif 'views' in dirs and 'models' in dirs:
                structure['architecture'] = 'mvvm'
            elif 'bloc' in dirs or 'blocs' in dirs:
                structure['architecture'] = 'bloc-pattern'

        return structure

    def _calculate_statistics(self, root: Path) -> Dict[str, Any]:
        """Calculate project statistics"""
        stats = {
            'dart_files': 0,
            'test_files': 0,
            'total_lines': 0,
            'widgets_count': 0,
            'screens_count': 0
        }

        lib_path = root / 'lib'
        test_path = root / 'test'

        if lib_path.exists():
            dart_files = list(lib_path.rglob('*.dart'))
            stats['dart_files'] = len(dart_files)

            for file in dart_files:
                try:
                    with open(file, 'r') as f:
                        content = f.read()
                        lines = content.split('\n')
                        stats['total_lines'] += len(lines)

                        # Count widgets
                        stats['widgets_count'] += content.count('extends StatelessWidget')
                        stats['widgets_count'] += content.count('extends StatefulWidget')

                        # Count screens (heuristic)
                        if 'screen' in file.name.lower() or 'page' in file.name.lower():
                            stats['screens_count'] += 1
                except:
                    pass

        if test_path.exists():
            stats['test_files'] = len(list(test_path.rglob('*_test.dart')))

        return stats

    def _extract_patterns(self, root: Path) -> List[Dict[str, Any]]:
        """Extract code patterns from project"""
        patterns = []
        lib_path = root / 'lib'

        if not lib_path.exists():
            return patterns

        pattern_types = [
            ('StatelessWidget', r'class\s+(\w+)\s+extends\s+StatelessWidget'),
            ('StatefulWidget', r'class\s+(\w+)\s+extends\s+StatefulWidget'),
            ('Provider', r'ChangeNotifierProvider|Provider\.of|context\.read|context\.watch'),
            ('Riverpod', r'ConsumerWidget|WidgetRef|StateNotifier|ref\.watch'),
            ('BLoC', r'extends\s+Bloc|extends\s+Cubit|BlocProvider|BlocBuilder'),
            ('GetX', r'GetxController|Obx\(|Get\.put'),
        ]

        for dart_file in lib_path.rglob('*.dart'):
            try:
                with open(dart_file, 'r') as f:
                    content = f.read()

                for pattern_name, pattern_regex in pattern_types:
                    matches = re.findall(pattern_regex, content)
                    if matches:
                        patterns.append({
                            'type': pattern_name,
                            'file': str(dart_file.relative_to(root)),
                            'count': len(matches) if isinstance(matches[0], str) else 1,
                            'matches': matches[:5] if isinstance(matches[0], str) else []
                        })
            except:
                pass

        return patterns[:50]

    def _analyze_dependencies(self, root: Path) -> Dict[str, Any]:
        """Analyze pubspec.yaml dependencies"""
        pubspec_path = root / 'pubspec.yaml'
        deps = {
            'dependencies': [],
            'dev_dependencies': [],
            'flutter_version': None,
            'dart_version': None
        }

        if not pubspec_path.exists():
            return deps

        try:
            with open(pubspec_path, 'r') as f:
                content = f.read()

            # Simple parsing (would use yaml library in production)
            in_deps = False
            in_dev_deps = False

            for line in content.split('\n'):
                line = line.strip()

                if line.startswith('dependencies:'):
                    in_deps = True
                    in_dev_deps = False
                    continue
                elif line.startswith('dev_dependencies:'):
                    in_deps = False
                    in_dev_deps = True
                    continue
                elif line.startswith('flutter:') or line.startswith('environment:'):
                    in_deps = False
                    in_dev_deps = False
                    continue

                if ':' in line and not line.startswith('#'):
                    parts = line.split(':')
                    pkg_name = parts[0].strip()
                    if pkg_name and not pkg_name.startswith('sdk'):
                        if in_deps:
                            deps['dependencies'].append(pkg_name)
                        elif in_dev_deps:
                            deps['dev_dependencies'].append(pkg_name)

            # Check for SDK version
            if 'sdk:' in content:
                sdk_match = re.search(r"sdk:\s*['\"]?>=?(\d+\.\d+\.\d+)", content)
                if sdk_match:
                    deps['dart_version'] = sdk_match.group(1)

        except Exception as e:
            logger.error(f"Error parsing pubspec: {e}")

        return deps

    def _check_best_practices(self, root: Path) -> Dict[str, Any]:
        """Check for Flutter best practices"""
        checks = {
            'has_readme': (root / 'README.md').exists(),
            'has_tests': (root / 'test').exists() and any((root / 'test').rglob('*_test.dart')),
            'has_analysis_options': (root / 'analysis_options.yaml').exists(),
            'has_gitignore': (root / '.gitignore').exists(),
            'uses_const_constructors': False,
            'has_documentation': False,
            'issues': []
        }

        lib_path = root / 'lib'
        if lib_path.exists():
            sample_files = list(lib_path.rglob('*.dart'))[:10]

            const_count = 0
            doc_count = 0
            for file in sample_files:
                try:
                    with open(file, 'r') as f:
                        content = f.read()
                        if 'const ' in content:
                            const_count += 1
                        if '///' in content or '/**' in content:
                            doc_count += 1
                except:
                    pass

            checks['uses_const_constructors'] = const_count > len(sample_files) * 0.3
            checks['has_documentation'] = doc_count > len(sample_files) * 0.2

        # Generate issues
        if not checks['has_tests']:
            checks['issues'].append('No test files found')
        if not checks['has_analysis_options']:
            checks['issues'].append('Missing analysis_options.yaml for linting')
        if not checks['uses_const_constructors']:
            checks['issues'].append('Consider using more const constructors')

        return checks

    def _calculate_health_score(self, analysis: Dict[str, Any]) -> int:
        """Calculate overall project health score"""
        score = 50  # Base score

        # Structure bonuses
        if analysis['structure'].get('has_lib'):
            score += 10
        if analysis['structure'].get('has_test'):
            score += 10
        if analysis['structure'].get('architecture') != 'unknown':
            score += 10

        # Best practices bonuses
        bp = analysis.get('best_practices', {})
        if bp.get('has_readme'):
            score += 5
        if bp.get('has_tests'):
            score += 10
        if bp.get('has_analysis_options'):
            score += 5
        if bp.get('uses_const_constructors'):
            score += 5
        if bp.get('has_documentation'):
            score += 5

        # Penalties
        issues = bp.get('issues', [])
        score -= len(issues) * 3

        return max(0, min(100, score))


handler = ProjectAnalysisHandler()

register_flutter_tool(
    tool_id="analyze_project",
    handler=handler.analyze_project,
    category="Project Analysis",
    description="Analyze existing Flutter project structure and patterns",
    params_schema={
        "type": "object",
        "properties": {
            "projectPath": {"type": "string"},
            "extractPatterns": {"type": "boolean"},
            "analyzeDependencies": {"type": "boolean"},
            "checkBestPractices": {"type": "boolean"},
            "saveToMemvid": {"type": "boolean"},
            "queryMemvid": {"type": "boolean"}
        },
        "required": ["projectPath"]
    },
    memvid_collections=["flutter-patterns"]
)
