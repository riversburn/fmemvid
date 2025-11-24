"""
State Management Handlers

Implements:
- setup_state_management: Setup Provider/Riverpod/GetX/MobX/Redux with examples
"""

import json
import subprocess
from typing import Dict, Any, Optional
from pathlib import Path

from fmemvid.memvid_integration import register_flutter_tool


class StateManagementHandler:
    """Handler for state management setup tools"""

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

    async def setup_state_management(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Setup state management solution with examples"""
        solution = args.get("solution", "provider")
        project_path = args.get("projectPath", ".")
        generate_examples = args.get("generateExamples", True)

        # Search Memvid for patterns
        inspiration = self._search_memvid(f"{solution} state management Flutter")

        setup_code = ""
        example_code = ""
        pubspec_deps = {}

        if solution == "provider":
            setup_code, example_code, pubspec_deps = self._generate_provider(generate_examples)
        elif solution == "riverpod":
            setup_code, example_code, pubspec_deps = self._generate_riverpod(generate_examples)
        elif solution == "getx":
            setup_code, example_code, pubspec_deps = self._generate_getx(generate_examples)
        elif solution == "mobx":
            setup_code, example_code, pubspec_deps = self._generate_mobx(generate_examples)
        elif solution == "redux":
            setup_code, example_code, pubspec_deps = self._generate_redux(generate_examples)
        else:
            return {
                "success": False,
                "error": f"Unknown state management solution: {solution}. Supported: provider, riverpod, getx, mobx, redux"
            }

        # Add inspiration comment if found
        if inspiration:
            setup_code = f"// INSPIRATION FOUND from Memvid:\n// {inspiration[:200]}...\n\n{setup_code}"

        return {
            "success": True,
            "solution": solution,
            "project_path": project_path,
            "setup_code": setup_code,
            "example_code": example_code if generate_examples else "",
            "pubspec_dependencies": pubspec_deps,
            "inspiration_found": bool(inspiration)
        }

    def _generate_provider(self, generate_examples: bool) -> tuple:
        """Generate Provider setup code"""
        pubspec_deps = {
            "dependencies": {
                "provider": "^6.1.2"
            }
        }

        setup_code = '''// Provider Setup
// Add to pubspec.yaml:
// dependencies:
//   provider: ^6.1.2

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

// Main App Setup
void main() {
  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AppState()),
        // Add more providers here
      ],
      child: const MyApp(),
    ),
  );
}

// App State Model
class AppState extends ChangeNotifier {
  // State variables
  int _counter = 0;
  bool _isLoading = false;
  List<String> _items = [];

  // Getters
  int get counter => _counter;
  bool get isLoading => _isLoading;
  List<String> get items => List.unmodifiable(_items);

  // Methods
  void incrementCounter() {
    _counter++;
    notifyListeners();
  }

  void setLoading(bool value) {
    _isLoading = value;
    notifyListeners();
  }

  void addItem(String item) {
    _items.add(item);
    notifyListeners();
  }

  void removeItem(int index) {
    _items.removeAt(index);
    notifyListeners();
  }

  void clearItems() {
    _items.clear();
    notifyListeners();
  }
}'''

        example_code = ""
        if generate_examples:
            example_code = '''// Example Widget using Provider
class CounterPage extends StatelessWidget {
  const CounterPage({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Provider Example')),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Text('Counter Value:'),
            // Consumer to rebuild only this part
            Consumer<AppState>(
              builder: (context, state, child) {
                return Text(
                  '${state.counter}',
                  style: Theme.of(context).textTheme.headlineLarge,
                );
              },
            ),
            // Using Selector for more granular rebuilds
            Selector<AppState, bool>(
              selector: (context, state) => state.isLoading,
              builder: (context, isLoading, child) {
                return isLoading
                    ? const CircularProgressIndicator()
                    : ElevatedButton(
                        onPressed: () {
                          // Using Provider.of with listen: false
                          Provider.of<AppState>(context, listen: false)
                              .incrementCounter();
                        },
                        child: const Text('Increment'),
                      );
              },
            ),
          ],
        ),
      ),
    );
  }
}'''

        return setup_code, example_code, pubspec_deps

    def _generate_riverpod(self, generate_examples: bool) -> tuple:
        """Generate Riverpod setup code"""
        pubspec_deps = {
            "dependencies": {
                "flutter_riverpod": "^2.4.0",
                "riverpod_annotation": "^2.3.0"
            },
            "dev_dependencies": {
                "build_runner": "^2.4.0",
                "riverpod_generator": "^2.3.0"
            }
        }

        setup_code = '''// Riverpod Setup
// Add to pubspec.yaml:
// dependencies:
//   flutter_riverpod: ^2.4.0
//   riverpod_annotation: ^2.3.0
// dev_dependencies:
//   build_runner: ^2.4.0
//   riverpod_generator: ^2.3.0

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:riverpod_annotation/riverpod_annotation.dart';

part 'main.g.dart';

// Main App Setup
void main() {
  runApp(
    const ProviderScope(
      child: MyApp(),
    ),
  );
}

// State Provider
final counterProvider = StateProvider<int>((ref) => 0);

// State Notifier Provider
class TodoList extends StateNotifier<List<Todo>> {
  TodoList() : super([]);

  void add(Todo todo) {
    state = [...state, todo];
  }

  void remove(String id) {
    state = state.where((todo) => todo.id != id).toList();
  }

  void toggle(String id) {
    state = [
      for (final todo in state)
        if (todo.id == id)
          todo.copyWith(completed: !todo.completed)
        else
          todo,
    ];
  }
}

final todoListProvider = StateNotifierProvider<TodoList, List<Todo>>((ref) {
  return TodoList();
});

// Generated Provider (using annotation)
@riverpod
class Counter extends _$Counter {
  @override
  int build() => 0;

  void increment() => state++;
  void decrement() => state--;
}

// Async Provider
@riverpod
Future<List<User>> fetchUsers(FetchUsersRef ref) async {
  final response = await http.get(Uri.parse('https://api.example.com/users'));
  final json = jsonDecode(response.body) as List;
  return json.map((e) => User.fromJson(e)).toList();
}

// Family Provider
@riverpod
Future<User> fetchUser(FetchUserRef ref, String userId) async {
  final response = await http.get(Uri.parse('https://api.example.com/users/$userId'));
  return User.fromJson(jsonDecode(response.body));
}

// Models
class Todo {
  final String id;
  final String title;
  final bool completed;

  Todo({required this.id, required this.title, this.completed = false});

  Todo copyWith({String? id, String? title, bool? completed}) {
    return Todo(
      id: id ?? this.id,
      title: title ?? this.title,
      completed: completed ?? this.completed,
    );
  }
}

class User {
  final String id;
  final String name;
  final String email;

  User({required this.id, required this.name, required this.email});

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id'],
      name: json['name'],
      email: json['email'],
    );
  }
}'''

        example_code = ""
        if generate_examples:
            example_code = '''// Example Widget using Riverpod
class HomePage extends ConsumerWidget {
  const HomePage({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // Watch providers
    final counter = ref.watch(counterProvider);
    final todos = ref.watch(todoListProvider);
    final asyncUsers = ref.watch(fetchUsersProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Riverpod Example')),
      body: Column(
        children: [
          // Counter section
          Card(
            child: ListTile(
              title: Text('Counter: $counter'),
              trailing: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  IconButton(
                    icon: const Icon(Icons.remove),
                    onPressed: () => ref.read(counterProvider.notifier).state--,
                  ),
                  IconButton(
                    icon: const Icon(Icons.add),
                    onPressed: () => ref.read(counterProvider.notifier).state++,
                  ),
                ],
              ),
            ),
          ),
          // Async data section
          Expanded(
            child: asyncUsers.when(
              data: (users) => ListView.builder(
                itemCount: users.length,
                itemBuilder: (context, index) {
                  final user = users[index];
                  return ListTile(
                    title: Text(user.name),
                    subtitle: Text(user.email),
                  );
                },
              ),
              loading: () => const Center(child: CircularProgressIndicator()),
              error: (error, stack) => Center(child: Text('Error: $error')),
            ),
          ),
        ],
      ),
    );
  }
}

// Consumer Widget for local state
class TodoListView extends ConsumerStatefulWidget {
  const TodoListView({Key? key}) : super(key: key);

  @override
  ConsumerState<TodoListView> createState() => _TodoListViewState();
}

class _TodoListViewState extends ConsumerState<TodoListView> {
  final _controller = TextEditingController();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final todos = ref.watch(todoListProvider);

    return Column(
      children: [
        TextField(
          controller: _controller,
          decoration: InputDecoration(
            hintText: 'Add todo',
            suffixIcon: IconButton(
              icon: const Icon(Icons.add),
              onPressed: () {
                if (_controller.text.isNotEmpty) {
                  ref.read(todoListProvider.notifier).add(
                    Todo(
                      id: DateTime.now().toString(),
                      title: _controller.text,
                    ),
                  );
                  _controller.clear();
                }
              },
            ),
          ),
        ),
        Expanded(
          child: ListView.builder(
            itemCount: todos.length,
            itemBuilder: (context, index) {
              final todo = todos[index];
              return CheckboxListTile(
                value: todo.completed,
                onChanged: (_) {
                  ref.read(todoListProvider.notifier).toggle(todo.id);
                },
                title: Text(todo.title),
                secondary: IconButton(
                  icon: const Icon(Icons.delete),
                  onPressed: () {
                    ref.read(todoListProvider.notifier).remove(todo.id);
                  },
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}'''

        return setup_code, example_code, pubspec_deps

    def _generate_getx(self, generate_examples: bool) -> tuple:
        """Generate GetX setup code"""
        pubspec_deps = {
            "dependencies": {
                "get": "^4.6.6"
            }
        }

        setup_code = '''// GetX Setup
// Add to pubspec.yaml:
// dependencies:
//   get: ^4.6.6

import 'package:flutter/material.dart';
import 'package:get/get.dart';

// Main App Setup
void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return GetMaterialApp(
      title: 'GetX Demo',
      theme: ThemeData(primarySwatch: Colors.blue),
      initialBinding: InitialBinding(),
      home: const HomePage(),
    );
  }
}

// Initial Binding
class InitialBinding extends Bindings {
  @override
  void dependencies() {
    Get.lazyPut<AppController>(() => AppController());
    Get.lazyPut<ApiService>(() => ApiService());
  }
}

// Controller
class AppController extends GetxController {
  // Observable variables
  final counter = 0.obs;
  final isLoading = false.obs;
  final items = <String>[].obs;
  final user = Rxn<User>();

  // Computed values
  String get counterText => 'Counter: ${counter.value}';
  bool get hasItems => items.isNotEmpty;

  // Methods
  void increment() => counter.value++;
  void decrement() => counter.value--;

  void addItem(String item) => items.add(item);
  void removeItem(int index) => items.removeAt(index);
  void clearItems() => items.clear();

  Future<void> fetchUser() async {
    try {
      isLoading.value = true;
      final apiService = Get.find<ApiService>();
      user.value = await apiService.getUser();
    } catch (e) {
      Get.snackbar('Error', 'Failed to fetch user: $e');
    } finally {
      isLoading.value = false;
    }
  }

  @override
  void onInit() {
    super.onInit();
    // Initialize data
    fetchUser();
  }

  @override
  void onClose() {
    // Cleanup
    super.onClose();
  }
}

// Service
class ApiService extends GetxService {
  Future<User> getUser() async {
    await Future.delayed(const Duration(seconds: 1));
    return User(id: '1', name: 'John Doe', email: 'john@example.com');
  }
}

// Model
class User {
  final String id;
  final String name;
  final String email;

  User({required this.id, required this.name, required this.email});
}'''

        example_code = ""
        if generate_examples:
            example_code = '''// Example Widget using GetX
class HomePage extends StatelessWidget {
  const HomePage({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    final AppController controller = Get.find();

    return Scaffold(
      appBar: AppBar(title: const Text('GetX Example')),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Using Obx for reactive UI
            Obx(() => Text(
              controller.counterText,
              style: Theme.of(context).textTheme.headlineLarge,
            )),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                ElevatedButton(
                  onPressed: controller.decrement,
                  child: const Text('-'),
                ),
                const SizedBox(width: 20),
                ElevatedButton(
                  onPressed: controller.increment,
                  child: const Text('+'),
                ),
              ],
            ),
            const SizedBox(height: 20),
            // Using GetBuilder for manual updates
            GetBuilder<AppController>(
              builder: (controller) {
                return controller.isLoading.value
                    ? const CircularProgressIndicator()
                    : controller.user.value != null
                        ? Card(
                            child: ListTile(
                              title: Text(controller.user.value!.name),
                              subtitle: Text(controller.user.value!.email),
                            ),
                          )
                        : const Text('No user data');
              },
            ),
            const SizedBox(height: 20),
            // Navigation example
            ElevatedButton(
              onPressed: () => Get.to(() => const SecondPage()),
              child: const Text('Go to Second Page'),
            ),
          ],
        ),
      ),
    );
  }
}

class SecondPage extends GetView<AppController> {
  const SecondPage({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Second Page')),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Obx(() => Text('Counter: ${controller.counter.value}')),
            ElevatedButton(
              onPressed: () {
                controller.increment();
                Get.snackbar(
                  'Success',
                  'Counter incremented!',
                  snackPosition: SnackPosition.BOTTOM,
                );
              },
              child: const Text('Increment & Show Snackbar'),
            ),
            ElevatedButton(
              onPressed: () => Get.back(),
              child: const Text('Go Back'),
            ),
          ],
        ),
      ),
    );
  }
}'''

        return setup_code, example_code, pubspec_deps

    def _generate_mobx(self, generate_examples: bool) -> tuple:
        """Generate MobX setup code"""
        pubspec_deps = {
            "dependencies": {
                "flutter_mobx": "^2.2.0",
                "mobx": "^2.3.0"
            },
            "dev_dependencies": {
                "build_runner": "^2.4.0",
                "mobx_codegen": "^2.6.0"
            }
        }

        setup_code = '''// MobX Setup
// Add to pubspec.yaml:
// dependencies:
//   flutter_mobx: ^2.2.0
//   mobx: ^2.3.0
// dev_dependencies:
//   build_runner: ^2.4.0
//   mobx_codegen: ^2.6.0

import 'package:flutter/material.dart';
import 'package:flutter_mobx/flutter_mobx.dart';
import 'package:mobx/mobx.dart';

part 'app_store.g.dart';

// Main App Setup
void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'MobX Demo',
      theme: ThemeData(primarySwatch: Colors.blue),
      home: HomePage(store: AppStore()),
    );
  }
}

// MobX Store (run: dart run build_runner build)
class AppStore = _AppStore with _$AppStore;

abstract class _AppStore with Store {
  // Observables
  @observable
  int counter = 0;

  @observable
  bool isLoading = false;

  @observable
  ObservableList<String> items = ObservableList<String>();

  @observable
  User? user;

  // Computed values
  @computed
  String get counterText => 'Counter: $counter';

  @computed
  bool get hasItems => items.isNotEmpty;

  @computed
  int get itemCount => items.length;

  // Actions
  @action
  void increment() {
    counter++;
  }

  @action
  void decrement() {
    counter--;
  }

  @action
  void setCounter(int value) {
    counter = value;
  }

  @action
  void addItem(String item) {
    items.add(item);
  }

  @action
  void removeItem(int index) {
    items.removeAt(index);
  }

  @action
  void clearItems() {
    items.clear();
  }

  @action
  Future<void> fetchUser() async {
    isLoading = true;
    try {
      await Future.delayed(const Duration(seconds: 1));
      user = User(id: '1', name: 'John Doe', email: 'john@example.com');
    } catch (e) {
      print('Error fetching user: $e');
    } finally {
      isLoading = false;
    }
  }

  // Reactions example (call in initState or constructor)
  late ReactionDisposer _counterReaction;

  void setupReactions() {
    _counterReaction = reaction(
      (_) => counter,
      (int newValue) {
        print('Counter changed to: $newValue');
        if (newValue >= 10) {
          print('Counter reached 10!');
        }
      },
    );
  }

  void dispose() {
    _counterReaction();
  }
}

// Model
class User {
  final String id;
  final String name;
  final String email;

  User({required this.id, required this.name, required this.email});
}'''

        example_code = ""
        if generate_examples:
            example_code = '''// Example Widget using MobX
class HomePage extends StatefulWidget {
  final AppStore store;

  const HomePage({Key? key, required this.store}) : super(key: key);

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  @override
  void initState() {
    super.initState();
    widget.store.setupReactions();
    widget.store.fetchUser();
  }

  @override
  void dispose() {
    widget.store.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('MobX Example')),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Using Observer for reactive UI
            Observer(
              builder: (_) => Text(
                widget.store.counterText,
                style: Theme.of(context).textTheme.headlineLarge,
              ),
            ),
            const SizedBox(height: 20),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                ElevatedButton(
                  onPressed: widget.store.decrement,
                  child: const Text('-'),
                ),
                const SizedBox(width: 20),
                ElevatedButton(
                  onPressed: widget.store.increment,
                  child: const Text('+'),
                ),
              ],
            ),
            const SizedBox(height: 20),
            // User card with loading state
            Observer(
              builder: (_) {
                if (widget.store.isLoading) {
                  return const CircularProgressIndicator();
                }
                if (widget.store.user != null) {
                  return Card(
                    child: ListTile(
                      title: Text(widget.store.user!.name),
                      subtitle: Text(widget.store.user!.email),
                    ),
                  );
                }
                return const Text('No user data');
              },
            ),
            const SizedBox(height: 20),
            // Items list
            Observer(
              builder: (_) => Text('Items: ${widget.store.itemCount}'),
            ),
            ElevatedButton(
              onPressed: () {
                widget.store.addItem('Item ${widget.store.itemCount + 1}');
              },
              child: const Text('Add Item'),
            ),
          ],
        ),
      ),
    );
  }
}

// Alternative: Using Observer widget directly
class CounterWidget extends StatelessWidget {
  final AppStore store;

  const CounterWidget({Key? key, required this.store}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Observer(
      builder: (_) => Column(
        children: [
          Text('Count: ${store.counter}'),
          Text('Has items: ${store.hasItems}'),
        ],
      ),
    );
  }
}'''

        return setup_code, example_code, pubspec_deps

    def _generate_redux(self, generate_examples: bool) -> tuple:
        """Generate Redux setup code"""
        pubspec_deps = {
            "dependencies": {
                "flutter_redux": "^0.10.0",
                "redux": "^5.0.0",
                "redux_thunk": "^0.4.0"
            }
        }

        setup_code = '''// Redux Setup
// Add to pubspec.yaml:
// dependencies:
//   flutter_redux: ^0.10.0
//   redux: ^5.0.0
//   redux_thunk: ^0.4.0

import 'package:flutter/material.dart';
import 'package:flutter_redux/flutter_redux.dart';
import 'package:redux/redux.dart';
import 'package:redux_thunk/redux_thunk.dart';

// Main App Setup
void main() {
  final store = Store<AppState>(
    appReducer,
    initialState: AppState.initial(),
    middleware: [thunkMiddleware, loggingMiddleware],
  );

  runApp(MyApp(store: store));
}

class MyApp extends StatelessWidget {
  final Store<AppState> store;

  const MyApp({Key? key, required this.store}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return StoreProvider<AppState>(
      store: store,
      child: MaterialApp(
        title: 'Redux Demo',
        theme: ThemeData(primarySwatch: Colors.blue),
        home: const HomePage(),
      ),
    );
  }
}

// App State
class AppState {
  final int counter;
  final bool isLoading;
  final List<String> items;
  final User? user;
  final String? error;

  AppState({
    required this.counter,
    required this.isLoading,
    required this.items,
    this.user,
    this.error,
  });

  factory AppState.initial() {
    return AppState(
      counter: 0,
      isLoading: false,
      items: [],
      user: null,
      error: null,
    );
  }

  AppState copyWith({
    int? counter,
    bool? isLoading,
    List<String>? items,
    User? user,
    String? error,
  }) {
    return AppState(
      counter: counter ?? this.counter,
      isLoading: isLoading ?? this.isLoading,
      items: items ?? this.items,
      user: user ?? this.user,
      error: error ?? this.error,
    );
  }
}

// Actions
class IncrementAction {}

class DecrementAction {}

class SetCounterAction {
  final int value;
  SetCounterAction(this.value);
}

class AddItemAction {
  final String item;
  AddItemAction(this.item);
}

class RemoveItemAction {
  final int index;
  RemoveItemAction(this.index);
}

class ClearItemsAction {}

class SetLoadingAction {
  final bool isLoading;
  SetLoadingAction(this.isLoading);
}

class SetUserAction {
  final User? user;
  SetUserAction(this.user);
}

class SetErrorAction {
  final String? error;
  SetErrorAction(this.error);
}

// Thunk Actions (async)
ThunkAction<AppState> fetchUserThunk() {
  return (Store<AppState> store) async {
    store.dispatch(SetLoadingAction(true));
    store.dispatch(SetErrorAction(null));

    try {
      await Future.delayed(const Duration(seconds: 1));
      final user = User(id: '1', name: 'John Doe', email: 'john@example.com');
      store.dispatch(SetUserAction(user));
    } catch (e) {
      store.dispatch(SetErrorAction(e.toString()));
    } finally {
      store.dispatch(SetLoadingAction(false));
    }
  };
}

// Reducers
AppState appReducer(AppState state, dynamic action) {
  return AppState(
    counter: counterReducer(state.counter, action),
    isLoading: loadingReducer(state.isLoading, action),
    items: itemsReducer(state.items, action),
    user: userReducer(state.user, action),
    error: errorReducer(state.error, action),
  );
}

int counterReducer(int state, dynamic action) {
  if (action is IncrementAction) {
    return state + 1;
  } else if (action is DecrementAction) {
    return state - 1;
  } else if (action is SetCounterAction) {
    return action.value;
  }
  return state;
}

bool loadingReducer(bool state, dynamic action) {
  if (action is SetLoadingAction) {
    return action.isLoading;
  }
  return state;
}

List<String> itemsReducer(List<String> state, dynamic action) {
  if (action is AddItemAction) {
    return [...state, action.item];
  } else if (action is RemoveItemAction) {
    return [...state]..removeAt(action.index);
  } else if (action is ClearItemsAction) {
    return [];
  }
  return state;
}

User? userReducer(User? state, dynamic action) {
  if (action is SetUserAction) {
    return action.user;
  }
  return state;
}

String? errorReducer(String? state, dynamic action) {
  if (action is SetErrorAction) {
    return action.error;
  }
  return state;
}

// Middleware
void loggingMiddleware(Store<AppState> store, dynamic action, NextDispatcher next) {
  print('Action: ${action.runtimeType}');
  print('State before: ${store.state}');
  next(action);
  print('State after: ${store.state}');
}

// Selectors
int selectCounter(AppState state) => state.counter;
bool selectIsLoading(AppState state) => state.isLoading;
List<String> selectItems(AppState state) => state.items;
User? selectUser(AppState state) => state.user;
String? selectError(AppState state) => state.error;
int selectItemCount(AppState state) => state.items.length;

// Model
class User {
  final String id;
  final String name;
  final String email;

  User({required this.id, required this.name, required this.email});
}'''

        example_code = ""
        if generate_examples:
            example_code = '''// Example Widget using Redux
class HomePage extends StatelessWidget {
  const HomePage({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Redux Example')),
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Using StoreConnector for counter
            StoreConnector<AppState, int>(
              converter: (store) => selectCounter(store.state),
              builder: (context, counter) {
                return Text(
                  'Counter: $counter',
                  style: Theme.of(context).textTheme.headlineLarge,
                );
              },
            ),
            const SizedBox(height: 20),
            // Buttons using StoreConnector
            StoreConnector<AppState, VoidCallback>(
              converter: (store) => () => store.dispatch(DecrementAction()),
              builder: (context, callback) {
                return ElevatedButton(
                  onPressed: callback,
                  child: const Text('-'),
                );
              },
            ),
            const SizedBox(width: 20),
            StoreConnector<AppState, VoidCallback>(
              converter: (store) => () => store.dispatch(IncrementAction()),
              builder: (context, callback) {
                return ElevatedButton(
                  onPressed: callback,
                  child: const Text('+'),
                );
              },
            ),
            const SizedBox(height: 20),
            // User card with loading state
            StoreConnector<AppState, _UserViewModel>(
              converter: (store) => _UserViewModel(
                isLoading: selectIsLoading(store.state),
                user: selectUser(store.state),
                error: selectError(store.state),
                onFetch: () => store.dispatch(fetchUserThunk()),
              ),
              builder: (context, vm) {
                if (vm.isLoading) {
                  return const CircularProgressIndicator();
                }
                if (vm.error != null) {
                  return Column(
                    children: [
                      Text('Error: ${vm.error}'),
                      ElevatedButton(
                        onPressed: vm.onFetch,
                        child: const Text('Retry'),
                      ),
                    ],
                  );
                }
                if (vm.user != null) {
                  return Card(
                    child: ListTile(
                      title: Text(vm.user!.name),
                      subtitle: Text(vm.user!.email),
                    ),
                  );
                }
                return ElevatedButton(
                  onPressed: vm.onFetch,
                  child: const Text('Fetch User'),
                );
              },
            ),
            const SizedBox(height: 20),
            // Items list
            StoreConnector<AppState, _ItemsViewModel>(
              converter: (store) => _ItemsViewModel(
                items: selectItems(store.state),
                itemCount: selectItemCount(store.state),
                onAdd: () => store.dispatch(AddItemAction('Item ${selectItemCount(store.state) + 1}')),
                onRemove: (index) => store.dispatch(RemoveItemAction(index)),
                onClear: () => store.dispatch(ClearItemsAction()),
              ),
              builder: (context, vm) {
                return Column(
                  children: [
                    Text('Items: ${vm.itemCount}'),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        ElevatedButton(
                          onPressed: vm.onAdd,
                          child: const Text('Add Item'),
                        ),
                        const SizedBox(width: 10),
                        ElevatedButton(
                          onPressed: vm.onClear,
                          child: const Text('Clear'),
                        ),
                      ],
                    ),
                  ],
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}

// View Models for StoreConnector
class _UserViewModel {
  final bool isLoading;
  final User? user;
  final String? error;
  final VoidCallback onFetch;

  _UserViewModel({
    required this.isLoading,
    required this.user,
    required this.error,
    required this.onFetch,
  });
}

class _ItemsViewModel {
  final List<String> items;
  final int itemCount;
  final VoidCallback onAdd;
  final Function(int) onRemove;
  final VoidCallback onClear;

  _ItemsViewModel({
    required this.items,
    required this.itemCount,
    required this.onAdd,
    required this.onRemove,
    required this.onClear,
  });
}'''

        return setup_code, example_code, pubspec_deps


# Create handler instance
handler = StateManagementHandler()

# Register tools with QR codes
register_flutter_tool(
    tool_id="setup_state_management",
    handler=handler.setup_state_management,
    category="State Management",
    description="Setup Provider/Riverpod/GetX/MobX/Redux with examples",
    params_schema={
        "type": "object",
        "properties": {
            "solution": {
                "type": "string",
                "enum": ["provider", "riverpod", "getx", "mobx", "redux"],
                "description": "State management solution to setup"
            },
            "projectPath": {
                "type": "string",
                "description": "Path to Flutter project"
            },
            "generateExamples": {
                "type": "boolean",
                "description": "Generate example widget code (default: true)"
            }
        },
        "required": ["solution", "projectPath"]
    },
    memvid_collections=["flutter-patterns", "flutter-packages"]
)
