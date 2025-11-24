"""
Tests for fmemvid/handlers/package_discovery.py - pub.dev API Integration
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import aiohttp

from fmemvid.handlers.package_discovery import PackageDiscoveryHandler


class TestPackageDiscoveryHandler:
    """Tests for PackageDiscoveryHandler"""

    @pytest.fixture
    def handler(self):
        return PackageDiscoveryHandler()


class TestDiscoverPackages:
    """Tests for discover_packages method"""

    @pytest.fixture
    def handler(self):
        return PackageDiscoveryHandler()

    @pytest.mark.asyncio
    async def test_discover_state_management(self, handler):
        """Test discovering state management packages"""
        result = await handler.discover_packages({
            'useCase': 'state management'
        })

        assert result['success'] is True
        packages = result['packages']
        package_names = [p['name'] for p in packages]
        assert 'provider' in package_names or 'riverpod' in package_names

    @pytest.mark.asyncio
    async def test_discover_networking(self, handler):
        """Test discovering networking packages"""
        result = await handler.discover_packages({
            'useCase': 'networking'
        })

        assert result['success'] is True
        packages = result['packages']
        package_names = [p['name'] for p in packages]
        assert 'dio' in package_names or 'http' in package_names

    @pytest.mark.asyncio
    async def test_discover_no_match(self, handler):
        """Test fallback when no category matches"""
        result = await handler.discover_packages({
            'useCase': 'something very specific and unknown'
        })

        assert result['success'] is True
        # Should provide search URL fallback
        assert len(result['packages']) >= 1


class TestFetchPackageFromPubdev:
    """Tests for _fetch_package_from_pubdev method"""

    @pytest.fixture
    def handler(self):
        return PackageDiscoveryHandler()

    @pytest.mark.asyncio
    async def test_fetch_package_success(self, handler, mock_pubdev_package_response,
                                          mock_pubdev_score_response, mock_aiohttp_session):
        """Test successful package fetch"""
        mock_session = mock_aiohttp_session({
            '/api/packages/provider': (mock_pubdev_package_response, 200),
            '/api/packages/provider/score': (mock_pubdev_score_response, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler._fetch_package_from_pubdev('provider')

            assert result is not None
            assert result['name'] == 'provider'
            assert 'version' in result
            assert 'likes' in result
            assert 'pub_points' in result

    @pytest.mark.asyncio
    async def test_fetch_package_not_found(self, handler, mock_aiohttp_session):
        """Test handling of non-existent package"""
        mock_session = mock_aiohttp_session({
            '/api/packages/nonexistent': ({}, 404)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler._fetch_package_from_pubdev('nonexistent')
            assert result is None

    @pytest.mark.asyncio
    async def test_fetch_package_timeout(self, handler):
        """Test handling of network timeout"""
        with patch('aiohttp.ClientSession') as mock_session_class:
            mock_session = MagicMock()
            mock_session.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session.__aexit__ = AsyncMock(return_value=None)
            mock_session.get = MagicMock(side_effect=asyncio.TimeoutError())
            mock_session_class.return_value = mock_session

            result = await handler._fetch_package_from_pubdev('provider')
            assert result is None


class TestGetPackageInfo:
    """Tests for _get_package_info method"""

    @pytest.fixture
    def handler(self):
        return PackageDiscoveryHandler()

    @pytest.mark.asyncio
    async def test_get_package_info_with_api(self, handler, mock_pubdev_package_response,
                                              mock_pubdev_score_response, mock_aiohttp_session):
        """Test getting package info with real API data"""
        mock_session = mock_aiohttp_session({
            '/api/packages/provider': (mock_pubdev_package_response, 200),
            '/api/packages/provider/score': (mock_pubdev_score_response, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler._get_package_info('provider')

            assert 'popularity' in result
            assert 'maintenance' in result
            assert 'raw_data' in result

    @pytest.mark.asyncio
    async def test_get_package_info_fallback(self, handler, mock_aiohttp_session):
        """Test fallback to cached data when API fails"""
        mock_session = mock_aiohttp_session({
            '/api/packages/provider': ({}, 500)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler._get_package_info('provider')

            # Should fall back to known packages cache
            assert result['popularity'] == 'high'
            assert 'raw_data' not in result


class TestComparePackages:
    """Tests for compare_packages method"""

    @pytest.fixture
    def handler(self):
        return PackageDiscoveryHandler()

    @pytest.mark.asyncio
    async def test_compare_packages_minimum(self, handler):
        """Test that at least 2 packages required"""
        result = await handler.compare_packages({
            'packages': ['provider']
        })

        assert result['success'] is False
        assert 'error' in result

    @pytest.mark.asyncio
    async def test_compare_packages_success(self, handler, mock_pubdev_package_response,
                                             mock_pubdev_score_response, mock_aiohttp_session):
        """Test successful package comparison"""
        mock_session = mock_aiohttp_session({
            '/api/packages/': (mock_pubdev_package_response, 200),
            '/score': (mock_pubdev_score_response, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler.compare_packages({
                'packages': ['provider', 'riverpod']
            })

            assert result['success'] is True
            assert 'comparison' in result
            assert 'features' in result['comparison']
            assert 'recommendation' in result['comparison']

    @pytest.mark.asyncio
    async def test_compare_packages_recommendation(self, handler, mock_aiohttp_session):
        """Test that recommendation is provided"""
        # Use fallback data
        mock_session = mock_aiohttp_session({})

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler.compare_packages({
                'packages': ['provider', 'getx']
            })

            assert result['success'] is True
            rec = result['comparison']['recommendation']
            assert 'package' in rec
            assert rec['package'] in ['provider', 'getx']


class TestEvaluatePackageQuality:
    """Tests for evaluate_package_quality method"""

    @pytest.fixture
    def handler(self):
        return PackageDiscoveryHandler()

    @pytest.mark.asyncio
    async def test_evaluate_package_required(self, handler):
        """Test that package name is required"""
        result = await handler.evaluate_package_quality({
            'packageName': ''
        })

        assert result['success'] is False

    @pytest.mark.asyncio
    async def test_evaluate_package_success(self, handler, mock_pubdev_package_response,
                                             mock_pubdev_score_response, mock_aiohttp_session):
        """Test successful package evaluation"""
        mock_session = mock_aiohttp_session({
            '/api/packages/provider': (mock_pubdev_package_response, 200),
            '/api/packages/provider/score': (mock_pubdev_score_response, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler.evaluate_package_quality({
                'packageName': 'provider'
            })

            assert result['success'] is True
            assert 'evaluation' in result
            assert 'overall_score' in result['evaluation']
            assert 'recommendation' in result['evaluation']

    @pytest.mark.asyncio
    async def test_evaluate_package_high_score(self, handler, mock_aiohttp_session):
        """Test high score recommendation"""
        # Use cached high-quality package
        mock_session = mock_aiohttp_session({})

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler.evaluate_package_quality({
                'packageName': 'provider'
            })

            assert result['success'] is True
            assert result['evaluation']['overall_score'] >= 80
            assert 'Highly recommended' in result['evaluation']['recommendation']


class TestSearchPubDev:
    """Tests for search_pub_dev method"""

    @pytest.fixture
    def handler(self):
        return PackageDiscoveryHandler()

    @pytest.mark.asyncio
    async def test_search_query_required(self, handler):
        """Test that search query is required"""
        result = await handler.search_pub_dev({
            'query': ''
        })

        assert result['success'] is False

    @pytest.mark.asyncio
    async def test_search_success(self, handler, mock_pubdev_search_response,
                                   mock_pubdev_package_response,
                                   mock_pubdev_score_response, mock_aiohttp_session):
        """Test successful pub.dev search"""
        mock_session = mock_aiohttp_session({
            '/api/search': (mock_pubdev_search_response, 200),
            '/api/packages/': (mock_pubdev_package_response, 200),
            '/score': (mock_pubdev_score_response, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler.search_pub_dev({
                'query': 'state management',
                'limit': 5
            })

            assert result['success'] is True
            assert 'results' in result
            assert len(result['results']) <= 5

    @pytest.mark.asyncio
    async def test_search_fallback(self, handler, mock_aiohttp_session):
        """Test fallback to local categories"""
        mock_session = mock_aiohttp_session({
            '/api/search': ({}, 500)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await handler.search_pub_dev({
                'query': 'state management'
            })

            assert result['success'] is True
            assert 'source' in result
            assert result['source'] == 'cache'


class TestAnalyzeDependencies:
    """Tests for analyze_dependencies method"""

    @pytest.fixture
    def handler(self):
        return PackageDiscoveryHandler()

    @pytest.mark.asyncio
    async def test_analyze_dependencies_success(self, handler, mock_flutter_project):
        """Test successful dependency analysis"""
        result = await handler.analyze_dependencies({
            'projectPath': mock_flutter_project
        })

        assert result['success'] is True
        assert 'analysis' in result
        assert 'dependencies' in result['analysis']
        deps = [d['name'] for d in result['analysis']['dependencies']]
        assert 'provider' in deps
        assert 'dio' in deps

    @pytest.mark.asyncio
    async def test_analyze_dependencies_project_not_found(self, handler):
        """Test error handling for missing project"""
        result = await handler.analyze_dependencies({
            'projectPath': '/nonexistent/project'
        })

        assert result['success'] is False

    @pytest.mark.asyncio
    async def test_analyze_dependencies_no_pubspec(self, handler, tmp_path):
        """Test error handling for missing pubspec.yaml"""
        result = await handler.analyze_dependencies({
            'projectPath': str(tmp_path)
        })

        assert result['success'] is False


import asyncio  # Required for TimeoutError in tests
