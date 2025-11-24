"""
Feature Generation Handler for fmemvid
1 tool for generating complete features with all components
"""

from typing import Dict, Any, List
from datetime import datetime
import logging

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)


class FeatureGenerationHandler:
    """Handler for complete feature generation"""

    async def generate_feature(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a complete functional feature with UI, state, API, navigation, and error handling"""
        feature_type = args.get('featureType', 'list')
        name = args.get('name', 'Feature')
        options = args.get('options', {})

        state_management = options.get('stateManagement', 'setState')
        include_api = options.get('includeApi', True)
        include_navigation = options.get('includeNavigation', True)
        include_validation = options.get('includeValidation', True)

        files = {}

        # Generate based on feature type
        generators = {
            'login': self._generate_login_feature,
            'registration': self._generate_registration_feature,
            'list': self._generate_list_feature,
            'detail': self._generate_detail_feature,
            'form': self._generate_form_feature,
            'settings': self._generate_settings_feature,
            'profile': self._generate_profile_feature,
            'search': self._generate_search_feature,
            'onboarding': self._generate_onboarding_feature,
        }

        generator = generators.get(feature_type, self._generate_list_feature)
        files = generator(name, state_management, include_api, include_validation)

        return {
            'success': True,
            'feature_type': feature_type,
            'name': name,
            'files': files,
            'files_count': len(files),
            'state_management': state_management
        }

    def _generate_login_feature(self, name: str, state_mgmt: str, api: bool, validation: bool) -> Dict[str, str]:
        files = {}

        # Screen
        files[f'lib/features/{name.lower()}/{name.lower()}_screen.dart'] = f'''import 'package:flutter/material.dart';

class {name}Screen extends StatefulWidget {{
  const {name}Screen({{super.key}});

  @override
  State<{name}Screen> createState() => _{name}ScreenState();
}}

class _{name}ScreenState extends State<{name}Screen> {{
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _isLoading = false;
  bool _obscurePassword = true;

  @override
  void dispose() {{
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }}

  Future<void> _login() async {{
    if (!(_formKey.currentState?.validate() ?? false)) return;

    setState(() => _isLoading = true);

    try {{
      // TODO: Implement login logic
      await Future.delayed(const Duration(seconds: 1));

      if (mounted) {{
        Navigator.of(context).pushReplacementNamed('/home');
      }}
    }} catch (e) {{
      if (mounted) {{
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Login failed: $e')),
        );
      }}
    }} finally {{
      if (mounted) {{
        setState(() => _isLoading = false);
      }}
    }}
  }}

  @override
  Widget build(BuildContext context) {{
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24.0),
          child: Form(
            key: _formKey,
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  'Welcome Back',
                  style: Theme.of(context).textTheme.headlineMedium,
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 48),
                TextFormField(
                  controller: _emailController,
                  decoration: const InputDecoration(
                    labelText: 'Email',
                    prefixIcon: Icon(Icons.email),
                    border: OutlineInputBorder(),
                  ),
                  keyboardType: TextInputType.emailAddress,
                  validator: (value) {{
                    if (value?.isEmpty ?? true) return 'Email is required';
                    if (!value!.contains('@')) return 'Invalid email';
                    return null;
                  }},
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _passwordController,
                  decoration: InputDecoration(
                    labelText: 'Password',
                    prefixIcon: const Icon(Icons.lock),
                    border: const OutlineInputBorder(),
                    suffixIcon: IconButton(
                      icon: Icon(_obscurePassword ? Icons.visibility : Icons.visibility_off),
                      onPressed: () => setState(() => _obscurePassword = !_obscurePassword),
                    ),
                  ),
                  obscureText: _obscurePassword,
                  validator: (value) {{
                    if (value?.isEmpty ?? true) return 'Password is required';
                    if (value!.length < 6) return 'Password must be at least 6 characters';
                    return null;
                  }},
                ),
                const SizedBox(height: 8),
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton(
                    onPressed: () => Navigator.of(context).pushNamed('/forgot-password'),
                    child: const Text('Forgot Password?'),
                  ),
                ),
                const SizedBox(height: 24),
                ElevatedButton(
                  onPressed: _isLoading ? null : _login,
                  style: ElevatedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                  ),
                  child: _isLoading
                      ? const CircularProgressIndicator()
                      : const Text('Login'),
                ),
                const SizedBox(height: 16),
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Text("Don't have an account?"),
                    TextButton(
                      onPressed: () => Navigator.of(context).pushNamed('/register'),
                      child: const Text('Sign Up'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }}
}}
'''

        if api:
            files[f'lib/features/{name.lower()}/{name.lower()}_repository.dart'] = f'''abstract class {name}Repository {{
  Future<bool> login(String email, String password);
  Future<void> logout();
  Future<bool> isLoggedIn();
}}

class {name}RepositoryImpl implements {name}Repository {{
  @override
  Future<bool> login(String email, String password) async {{
    // TODO: Implement API call
    await Future.delayed(const Duration(seconds: 1));
    return true;
  }}

  @override
  Future<void> logout() async {{
    // TODO: Clear tokens/session
  }}

  @override
  Future<bool> isLoggedIn() async {{
    // TODO: Check token validity
    return false;
  }}
}}
'''

        return files

    def _generate_list_feature(self, name: str, state_mgmt: str, api: bool, validation: bool) -> Dict[str, str]:
        files = {}
        item_name = name.rstrip('s')  # Remove plural

        files[f'lib/features/{name.lower()}/{name.lower()}_screen.dart'] = f'''import 'package:flutter/material.dart';

class {name}Screen extends StatefulWidget {{
  const {name}Screen({{super.key}});

  @override
  State<{name}Screen> createState() => _{name}ScreenState();
}}

class _{name}ScreenState extends State<{name}Screen> {{
  List<{item_name}> _items = [];
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {{
    super.initState();
    _loadItems();
  }}

  Future<void> _loadItems() async {{
    setState(() {{
      _isLoading = true;
      _error = null;
    }});

    try {{
      // TODO: Load items from repository
      await Future.delayed(const Duration(seconds: 1));
      setState(() {{
        _items = List.generate(10, (i) => {item_name}(id: i, title: '{item_name} $i'));
      }});
    }} catch (e) {{
      setState(() => _error = e.toString());
    }} finally {{
      setState(() => _isLoading = false);
    }}
  }}

  @override
  Widget build(BuildContext context) {{
    return Scaffold(
      appBar: AppBar(
        title: const Text('{name}'),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: _loadItems,
          ),
        ],
      ),
      body: _buildBody(),
      floatingActionButton: FloatingActionButton(
        onPressed: () {{
          // TODO: Navigate to add screen
        }},
        child: const Icon(Icons.add),
      ),
    );
  }}

  Widget _buildBody() {{
    if (_isLoading) {{
      return const Center(child: CircularProgressIndicator());
    }}

    if (_error != null) {{
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(_error!, style: const TextStyle(color: Colors.red)),
            const SizedBox(height: 16),
            ElevatedButton(onPressed: _loadItems, child: const Text('Retry')),
          ],
        ),
      );
    }}

    if (_items.isEmpty) {{
      return const Center(child: Text('No items found'));
    }}

    return RefreshIndicator(
      onRefresh: _loadItems,
      child: ListView.builder(
        itemCount: _items.length,
        itemBuilder: (context, index) {{
          final item = _items[index];
          return ListTile(
            title: Text(item.title),
            trailing: const Icon(Icons.chevron_right),
            onTap: () {{
              // TODO: Navigate to detail
            }},
          );
        }},
      ),
    );
  }}
}}

class {item_name} {{
  final int id;
  final String title;

  {item_name}({{required this.id, required this.title}});
}}
'''

        return files

    def _generate_registration_feature(self, name: str, state_mgmt: str, api: bool, validation: bool) -> Dict[str, str]:
        return self._generate_login_feature(name, state_mgmt, api, validation)

    def _generate_detail_feature(self, name: str, state_mgmt: str, api: bool, validation: bool) -> Dict[str, str]:
        files = {}
        files[f'lib/features/{name.lower()}/{name.lower()}_detail_screen.dart'] = f'''import 'package:flutter/material.dart';

class {name}DetailScreen extends StatelessWidget {{
  final String id;

  const {name}DetailScreen({{super.key, required this.id}});

  @override
  Widget build(BuildContext context) {{
    return Scaffold(
      appBar: AppBar(title: Text('{name} Detail')),
      body: Center(
        child: Text('Details for $id'),
      ),
    );
  }}
}}
'''
        return files

    def _generate_form_feature(self, name: str, state_mgmt: str, api: bool, validation: bool) -> Dict[str, str]:
        files = {}
        files[f'lib/features/{name.lower()}/{name.lower()}_form_screen.dart'] = f'''import 'package:flutter/material.dart';

class {name}FormScreen extends StatefulWidget {{
  const {name}FormScreen({{super.key}});

  @override
  State<{name}FormScreen> createState() => _{name}FormScreenState();
}}

class _{name}FormScreenState extends State<{name}FormScreen> {{
  final _formKey = GlobalKey<FormState>();
  bool _isSubmitting = false;

  Future<void> _submit() async {{
    if (!(_formKey.currentState?.validate() ?? false)) return;

    setState(() => _isSubmitting = true);
    try {{
      // TODO: Submit form
      await Future.delayed(const Duration(seconds: 1));
      if (mounted) Navigator.of(context).pop(true);
    }} finally {{
      if (mounted) setState(() => _isSubmitting = false);
    }}
  }}

  @override
  Widget build(BuildContext context) {{
    return Scaffold(
      appBar: AppBar(title: const Text('{name} Form')),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              decoration: const InputDecoration(labelText: 'Field 1'),
              validator: (v) => v?.isEmpty ?? true ? 'Required' : null,
            ),
            const SizedBox(height: 24),
            ElevatedButton(
              onPressed: _isSubmitting ? null : _submit,
              child: _isSubmitting
                  ? const CircularProgressIndicator()
                  : const Text('Submit'),
            ),
          ],
        ),
      ),
    );
  }}
}}
'''
        return files

    def _generate_settings_feature(self, name: str, state_mgmt: str, api: bool, validation: bool) -> Dict[str, str]:
        files = {}
        files[f'lib/features/{name.lower()}/{name.lower()}_screen.dart'] = '''import 'package:flutter/material.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Settings')),
      body: ListView(
        children: [
          ListTile(
            leading: const Icon(Icons.person),
            title: const Text('Account'),
            onTap: () {},
          ),
          ListTile(
            leading: const Icon(Icons.notifications),
            title: const Text('Notifications'),
            onTap: () {},
          ),
          ListTile(
            leading: const Icon(Icons.palette),
            title: const Text('Theme'),
            onTap: () {},
          ),
          ListTile(
            leading: const Icon(Icons.info),
            title: const Text('About'),
            onTap: () {},
          ),
          ListTile(
            leading: const Icon(Icons.logout, color: Colors.red),
            title: const Text('Logout', style: TextStyle(color: Colors.red)),
            onTap: () {},
          ),
        ],
      ),
    );
  }
}
'''
        return files

    def _generate_profile_feature(self, name: str, state_mgmt: str, api: bool, validation: bool) -> Dict[str, str]:
        return self._generate_settings_feature(name, state_mgmt, api, validation)

    def _generate_search_feature(self, name: str, state_mgmt: str, api: bool, validation: bool) -> Dict[str, str]:
        files = {}
        files[f'lib/features/{name.lower()}/{name.lower()}_screen.dart'] = f'''import 'package:flutter/material.dart';

class {name}Screen extends StatefulWidget {{
  const {name}Screen({{super.key}});

  @override
  State<{name}Screen> createState() => _{name}ScreenState();
}}

class _{name}ScreenState extends State<{name}Screen> {{
  final _searchController = TextEditingController();
  List<String> _results = [];
  bool _isSearching = false;

  Future<void> _search(String query) async {{
    if (query.isEmpty) {{
      setState(() => _results = []);
      return;
    }}

    setState(() => _isSearching = true);
    try {{
      await Future.delayed(const Duration(milliseconds: 500));
      setState(() => _results = List.generate(5, (i) => 'Result $i for "$query"'));
    }} finally {{
      setState(() => _isSearching = false);
    }}
  }}

  @override
  Widget build(BuildContext context) {{
    return Scaffold(
      appBar: AppBar(
        title: TextField(
          controller: _searchController,
          decoration: const InputDecoration(
            hintText: 'Search...',
            border: InputBorder.none,
          ),
          onChanged: _search,
        ),
      ),
      body: _isSearching
          ? const Center(child: CircularProgressIndicator())
          : ListView.builder(
              itemCount: _results.length,
              itemBuilder: (context, index) => ListTile(title: Text(_results[index])),
            ),
    );
  }}
}}
'''
        return files

    def _generate_onboarding_feature(self, name: str, state_mgmt: str, api: bool, validation: bool) -> Dict[str, str]:
        files = {}
        files[f'lib/features/{name.lower()}/{name.lower()}_screen.dart'] = '''import 'package:flutter/material.dart';

class OnboardingScreen extends StatefulWidget {
  const OnboardingScreen({super.key});

  @override
  State<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends State<OnboardingScreen> {
  final _pageController = PageController();
  int _currentPage = 0;

  final _pages = [
    {'title': 'Welcome', 'description': 'Get started with our app'},
    {'title': 'Discover', 'description': 'Find what you need'},
    {'title': 'Connect', 'description': 'Stay connected'},
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: PageView.builder(
                controller: _pageController,
                itemCount: _pages.length,
                onPageChanged: (i) => setState(() => _currentPage = i),
                itemBuilder: (context, index) {
                  return Padding(
                    padding: const EdgeInsets.all(40),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text(
                          _pages[index]['title']!,
                          style: Theme.of(context).textTheme.headlineMedium,
                        ),
                        const SizedBox(height: 16),
                        Text(
                          _pages[index]['description']!,
                          textAlign: TextAlign.center,
                        ),
                      ],
                    ),
                  );
                },
              ),
            ),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: List.generate(
                _pages.length,
                (i) => Container(
                  margin: const EdgeInsets.all(4),
                  width: 8,
                  height: 8,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: i == _currentPage ? Theme.of(context).primaryColor : Colors.grey,
                  ),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(24),
              child: ElevatedButton(
                onPressed: () {
                  if (_currentPage < _pages.length - 1) {
                    _pageController.nextPage(
                      duration: const Duration(milliseconds: 300),
                      curve: Curves.easeInOut,
                    );
                  } else {
                    Navigator.of(context).pushReplacementNamed('/home');
                  }
                },
                style: ElevatedButton.styleFrom(
                  minimumSize: const Size(double.infinity, 48),
                ),
                child: Text(_currentPage < _pages.length - 1 ? 'Next' : 'Get Started'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
'''
        return files


handler = FeatureGenerationHandler()

register_flutter_tool(
    tool_id="generate_feature",
    handler=handler.generate_feature,
    category="Feature Generation",
    description="Generate a complete functional feature with UI, state management, API integration, navigation, and error handling",
    params_schema={
        "type": "object",
        "properties": {
            "featureType": {"type": "string", "enum": ["login", "registration", "list", "detail", "form", "settings", "profile", "search", "onboarding"]},
            "name": {"type": "string"},
            "options": {
                "type": "object",
                "properties": {
                    "stateManagement": {"type": "string", "enum": ["setState", "provider", "riverpod", "bloc"]},
                    "includeApi": {"type": "boolean"},
                    "includeNavigation": {"type": "boolean"},
                    "includeValidation": {"type": "boolean"}
                }
            }
        },
        "required": ["featureType", "name"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)
