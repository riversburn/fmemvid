"""
Package Discovery Handler for fmemvid
5 tools for package search, comparison, and evaluation with real pub.dev API
"""

import json
import subprocess
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime
import logging
import aiohttp
import asyncio

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)

# pub.dev API base URL
PUB_DEV_API = "https://pub.dev/api"


class PackageDiscoveryHandler:
    """Handler for package discovery and evaluation tools"""

    POPULAR_PACKAGES = {
        'state management': ['provider', 'riverpod', 'bloc', 'getx', 'mobx'],
        'networking': ['dio', 'http', 'retrofit', 'chopper'],
        'local storage': ['shared_preferences', 'hive', 'sqflite', 'isar', 'drift'],
        'navigation': ['go_router', 'auto_route', 'beamer'],
        'ui': ['flutter_hooks', 'animations', 'flutter_animate', 'shimmer'],
        'testing': ['mockito', 'mocktail', 'bloc_test', 'golden_toolkit'],
        'forms': ['flutter_form_builder', 'reactive_forms'],
        'images': ['cached_network_image', 'flutter_svg', 'photo_view'],
        'firebase': ['firebase_core', 'firebase_auth', 'cloud_firestore'],
    }

    async def discover_packages(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Discover packages for a specific use case"""
        use_case = args.get('useCase', '')
        requirements = args.get('requirements', {})

        use_case_lower = use_case.lower()
        recommended = []

        # Match use case to known categories
        for category, packages in self.POPULAR_PACKAGES.items():
            if category in use_case_lower or use_case_lower in category:
                for pkg in packages:
                    recommended.append({
                        'name': pkg,
                        'category': category,
                        'pub_url': f'https://pub.dev/packages/{pkg}',
                        'recommended': True
                    })

        # If no match, search Memvid
        if not recommended:
            recommended = [
                {
                    'name': 'Search pub.dev for:',
                    'query': use_case,
                    'url': f'https://pub.dev/packages?q={use_case.replace(" ", "+")}'
                }
            ]

        return {
            'success': True,
            'use_case': use_case,
            'packages': recommended[:10],
            'total_found': len(recommended)
        }

    async def compare_packages(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Compare multiple packages using real pub.dev data"""
        packages = args.get('packages', [])

        if len(packages) < 2:
            return {'success': False, 'error': 'Need at least 2 packages to compare'}

        comparison = {
            'packages': packages,
            'features': {},
            'raw_data': {},
            'recommendation': None
        }

        # Feature comparison matrix
        features = ['popularity', 'maintenance', 'null_safety', 'documentation', 'community']

        # Fetch all packages in parallel
        tasks = [self._get_package_info(pkg) for pkg in packages]
        results = await asyncio.gather(*tasks)
        package_data = dict(zip(packages, results))

        # Store raw data if available
        for pkg, data in package_data.items():
            if 'raw_data' in data:
                comparison['raw_data'][pkg] = data['raw_data']

        # Build comparison
        for feature in features:
            comparison['features'][feature] = {}
            for pkg in packages:
                comparison['features'][feature][pkg] = package_data[pkg].get(feature, 'unknown')

        # Generate recommendation based on scores
        score_map = {'high': 3, 'medium': 2, 'low': 1, 'yes': 3, 'no': 0, 'unknown': 0}
        scores = {pkg: sum(score_map.get(package_data[pkg].get(f), 0) for f in features) for pkg in packages}
        best = max(scores, key=scores.get)
        comparison['recommendation'] = {
            'package': best,
            'score': scores[best],
            'reason': f'Best overall score ({scores[best]}/{len(features) * 3}) across {len(features)} criteria'
        }

        return {
            'success': True,
            'comparison': comparison
        }

    async def _fetch_package_from_pubdev(self, package_name: str) -> Optional[Dict[str, Any]]:
        """Fetch real package information from pub.dev API"""
        try:
            async with aiohttp.ClientSession() as session:
                # Get package info
                async with session.get(
                    f"{PUB_DEV_API}/packages/{package_name}",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status != 200:
                        return None
                    data = await response.json()

                # Get package score
                async with session.get(
                    f"{PUB_DEV_API}/packages/{package_name}/score",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as score_response:
                    score_data = {}
                    if score_response.status == 200:
                        score_data = await score_response.json()

                return {
                    'name': package_name,
                    'version': data.get('latest', {}).get('version', 'unknown'),
                    'description': data.get('latest', {}).get('pubspec', {}).get('description', ''),
                    'homepage': data.get('latest', {}).get('pubspec', {}).get('homepage', ''),
                    'repository': data.get('latest', {}).get('pubspec', {}).get('repository', ''),
                    'pub_url': f'https://pub.dev/packages/{package_name}',
                    'likes': score_data.get('likeCount', 0),
                    'pub_points': score_data.get('grantedPoints', 0),
                    'max_points': score_data.get('maxPoints', 0),
                    'popularity': score_data.get('popularityScore', 0),
                    'updated': data.get('latest', {}).get('published', ''),
                    'sdk_constraint': data.get('latest', {}).get('pubspec', {}).get('environment', {}).get('sdk', ''),
                }
        except Exception as e:
            logger.error(f"Error fetching package {package_name}: {e}")
            return None

    async def _get_package_info(self, package_name: str) -> Dict[str, Any]:
        """Get package information from pub.dev with fallback to cached data"""
        # Try to fetch from pub.dev
        pub_data = await self._fetch_package_from_pubdev(package_name)

        if pub_data:
            # Convert pub.dev data to our format
            popularity = pub_data.get('popularity', 0)
            pub_points = pub_data.get('pub_points', 0)
            max_points = pub_data.get('max_points', 140)

            # Calculate scores
            pop_level = 'high' if popularity > 0.8 else ('medium' if popularity > 0.5 else 'low')
            maint_level = 'high' if pub_points > 100 else ('medium' if pub_points > 70 else 'low')

            return {
                'popularity': pop_level,
                'maintenance': maint_level,
                'null_safety': 'yes',  # All modern packages support null safety
                'documentation': 'high' if pub_points > 90 else 'medium',
                'community': 'high' if pub_data.get('likes', 0) > 500 else ('medium' if pub_data.get('likes', 0) > 100 else 'low'),
                'raw_data': pub_data
            }

        # Fallback to known packages cache
        known_packages = {
            'provider': {'popularity': 'high', 'maintenance': 'high', 'null_safety': 'yes', 'documentation': 'high', 'community': 'high'},
            'riverpod': {'popularity': 'high', 'maintenance': 'high', 'null_safety': 'yes', 'documentation': 'high', 'community': 'high'},
            'bloc': {'popularity': 'high', 'maintenance': 'high', 'null_safety': 'yes', 'documentation': 'high', 'community': 'high'},
            'getx': {'popularity': 'high', 'maintenance': 'medium', 'null_safety': 'yes', 'documentation': 'medium', 'community': 'high'},
            'mobx': {'popularity': 'medium', 'maintenance': 'high', 'null_safety': 'yes', 'documentation': 'high', 'community': 'medium'},
            'dio': {'popularity': 'high', 'maintenance': 'high', 'null_safety': 'yes', 'documentation': 'high', 'community': 'high'},
            'http': {'popularity': 'high', 'maintenance': 'high', 'null_safety': 'yes', 'documentation': 'high', 'community': 'high'},
        }

        return known_packages.get(package_name, {
            'popularity': 'unknown',
            'maintenance': 'unknown',
            'null_safety': 'unknown',
            'documentation': 'unknown',
            'community': 'unknown'
        })

    async def evaluate_package_quality(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate quality of a specific package using real pub.dev data"""
        package_name = args.get('packageName', '')

        if not package_name:
            return {'success': False, 'error': 'Package name required'}

        # Fetch real package data
        pub_data = await self._fetch_package_from_pubdev(package_name)
        info = await self._get_package_info(package_name)

        evaluation = {
            'package': package_name,
            'pub_url': f'https://pub.dev/packages/{package_name}',
            'scores': {},
            'overall_score': 0,
            'recommendation': 'unknown',
            'pros': [],
            'cons': [],
            'details': {}
        }

        # Add real data if available
        if pub_data:
            evaluation['details'] = {
                'version': pub_data.get('version'),
                'description': pub_data.get('description'),
                'likes': pub_data.get('likes'),
                'pub_points': pub_data.get('pub_points'),
                'max_points': pub_data.get('max_points'),
                'popularity_score': pub_data.get('popularity'),
                'last_updated': pub_data.get('updated'),
                'sdk_constraint': pub_data.get('sdk_constraint'),
            }

        # Calculate scores
        score_map = {'high': 100, 'medium': 70, 'low': 40, 'yes': 100, 'no': 0, 'unknown': 50}

        total = 0
        count = 0
        for key, value in info.items():
            if key == 'raw_data':
                continue
            score = score_map.get(value, 50)
            evaluation['scores'][key] = score
            total += score
            count += 1

            if score >= 80:
                evaluation['pros'].append(f'Good {key}')
            elif score < 50:
                evaluation['cons'].append(f'Poor {key}')

        if count > 0:
            evaluation['overall_score'] = total // count

        if evaluation['overall_score'] >= 80:
            evaluation['recommendation'] = 'Highly recommended'
        elif evaluation['overall_score'] >= 60:
            evaluation['recommendation'] = 'Recommended with caution'
        else:
            evaluation['recommendation'] = 'Consider alternatives'

        return {
            'success': True,
            'evaluation': evaluation
        }

    async def analyze_dependencies(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze project dependencies"""
        project_path = args.get('projectPath')

        if not project_path or not Path(project_path).exists():
            return {'success': False, 'error': 'Project path not found'}

        pubspec_path = Path(project_path) / 'pubspec.yaml'
        if not pubspec_path.exists():
            return {'success': False, 'error': 'pubspec.yaml not found'}

        analysis = {
            'dependencies': [],
            'dev_dependencies': [],
            'outdated': [],
            'security_concerns': [],
            'recommendations': []
        }

        try:
            with open(pubspec_path, 'r') as f:
                content = f.read()

            # Simple parsing
            in_deps = False
            in_dev_deps = False

            for line in content.split('\n'):
                stripped = line.strip()
                indent_level = len(line) - len(line.lstrip())

                # Section headers (no indentation)
                if indent_level == 0:
                    if stripped == 'dependencies:':
                        in_deps = True
                        in_dev_deps = False
                        continue
                    elif stripped == 'dev_dependencies:':
                        in_deps = False
                        in_dev_deps = True
                        continue
                    elif stripped and not stripped.startswith('#'):
                        # Other top-level section (environment, flutter, etc.)
                        in_deps = False
                        in_dev_deps = False
                        continue

                # Skip sdk entries and nested config (2-space indent for deps, 4+ for nested)
                if indent_level >= 4 or stripped.startswith('sdk:'):
                    continue

                if ':' in stripped and not stripped.startswith('#') and indent_level == 2:
                    parts = stripped.split(':')
                    pkg_name = parts[0].strip()
                    version = parts[1].strip() if len(parts) > 1 else ''

                    # Skip flutter SDK entries
                    if pkg_name in ('flutter', 'flutter_test', 'flutter_localizations'):
                        continue

                    if pkg_name:
                        pkg_info = {
                            'name': pkg_name,
                            'version': version,
                            'pub_url': f'https://pub.dev/packages/{pkg_name}'
                        }

                        if in_deps:
                            analysis['dependencies'].append(pkg_info)
                        elif in_dev_deps:
                            analysis['dev_dependencies'].append(pkg_info)

            # Generate recommendations
            dep_names = [d['name'] for d in analysis['dependencies']]

            if 'provider' in dep_names and 'riverpod' in dep_names:
                analysis['recommendations'].append('Consider using only one state management solution')

            if len(analysis['dependencies']) > 30:
                analysis['recommendations'].append('High number of dependencies - consider pruning unused packages')

        except Exception as e:
            return {'success': False, 'error': str(e)}

        return {
            'success': True,
            'analysis': analysis
        }

    async def search_pub_dev(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Search pub.dev for packages using real API"""
        query = args.get('query', '')
        limit = args.get('limit', 10)
        page = args.get('page', 1)

        if not query:
            return {'success': False, 'error': 'Search query required'}

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{PUB_DEV_API}/search",
                    params={'q': query, 'page': page},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        packages = data.get('packages', [])

                        results = []
                        for pkg in packages[:limit]:
                            pkg_name = pkg.get('package', '')
                            # Fetch additional details for each package
                            pkg_info = await self._fetch_package_from_pubdev(pkg_name)
                            if pkg_info:
                                results.append({
                                    'name': pkg_name,
                                    'description': pkg_info.get('description', ''),
                                    'version': pkg_info.get('version', ''),
                                    'url': f'https://pub.dev/packages/{pkg_name}',
                                    'likes': pkg_info.get('likes', 0),
                                    'pub_points': pkg_info.get('pub_points', 0),
                                    'popularity': pkg_info.get('popularity', 0),
                                })
                            else:
                                results.append({
                                    'name': pkg_name,
                                    'url': f'https://pub.dev/packages/{pkg_name}'
                                })

                        return {
                            'success': True,
                            'query': query,
                            'results': results,
                            'total': len(packages),
                            'page': page
                        }
                    else:
                        # Fallback to local cache
                        pass

        except Exception as e:
            logger.error(f"pub.dev search error: {e}")

        # Fallback to local category matching
        results = []
        query_lower = query.lower()

        for category, packages in self.POPULAR_PACKAGES.items():
            if query_lower in category:
                for pkg in packages[:limit]:
                    results.append({
                        'name': pkg,
                        'description': f'Popular {category} package',
                        'url': f'https://pub.dev/packages/{pkg}',
                        'category': category
                    })

        if not results:
            results = [{
                'message': f'Search pub.dev directly',
                'url': f'https://pub.dev/packages?q={query.replace(" ", "+")}'
            }]

        return {
            'success': True,
            'query': query,
            'results': results[:limit],
            'total': len(results),
            'source': 'cache'
        }


handler = PackageDiscoveryHandler()

register_flutter_tool(
    tool_id="discover_packages",
    handler=handler.discover_packages,
    category="Package Discovery",
    description="Discover packages for a specific use case",
    params_schema={
        "type": "object",
        "properties": {
            "useCase": {"type": "string"},
            "requirements": {"type": "object"}
        },
        "required": ["useCase"]
    },
    memvid_collections=["flutter-packages"]
)

register_flutter_tool(
    tool_id="compare_packages",
    handler=handler.compare_packages,
    category="Package Discovery",
    description="Compare multiple packages",
    params_schema={
        "type": "object",
        "properties": {
            "packages": {"type": "array", "items": {"type": "string"}}
        },
        "required": ["packages"]
    },
    memvid_collections=["flutter-packages"]
)

register_flutter_tool(
    tool_id="evaluate_package_quality",
    handler=handler.evaluate_package_quality,
    category="Package Discovery",
    description="Evaluate quality of a specific package",
    params_schema={
        "type": "object",
        "properties": {
            "packageName": {"type": "string"}
        },
        "required": ["packageName"]
    },
    memvid_collections=["flutter-packages"]
)

register_flutter_tool(
    tool_id="analyze_dependencies",
    handler=handler.analyze_dependencies,
    category="Package Discovery",
    description="Analyze project dependencies",
    params_schema={
        "type": "object",
        "properties": {
            "projectPath": {"type": "string"}
        },
        "required": ["projectPath"]
    },
    memvid_collections=["flutter-packages"]
)

register_flutter_tool(
    tool_id="search_pub_dev",
    handler=handler.search_pub_dev,
    category="Package Discovery",
    description="Search pub.dev for packages",
    params_schema={
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "limit": {"type": "number"}
        },
        "required": ["query"]
    },
    memvid_collections=["flutter-packages"]
)
