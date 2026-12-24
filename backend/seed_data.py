"""Seed categories, preserved + expanded questions, achievements, daily challenge, and demo players."""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

from .auth import hash_password
from .database import Database
from .gamification import compute_level, compute_rank

CATEGORIES: list[tuple[str, str, str, str, str, int]] = [
    ("dsa", "Data Structures and Algorithms", "Arrays, linked lists, trees, graphs, sorting, searching, and complexity.", "git-branch", "#38bdf8", 1),
    ("ai", "Artificial Intelligence", "Machine learning, neural networks, search algorithms, NLP, and reasoning.", "cpu", "#a855f7", 2),
    ("oop", "Object-Oriented Programming", "Encapsulation, inheritance, polymorphism, abstraction, and SOLID principles.", "box", "#10b981", 3),
    ("pf", "Programming Fundamentals", "Control flow, recursion, memory basics, debugging, and problem solving.", "terminal", "#f59e0b", 4),
    ("cpp", "C++ Programming", "Pointers, references, STL, templates, RAII, move semantics, and memory.", "code", "#06b6d4", 5),
    ("python", "Python", "Pythonic idioms, generators, decorators, async, data structures, and typing.", "zap", "#eab308", 6),
    ("dbms", "Database Management Systems", "SQL, normalization, ACID transactions, indexing, B+ trees, and query plans.", "database", "#ec4899", 7),
    ("os", "Operating Systems", "Processes, threads, CPU scheduling, deadlocks, virtual memory, and filesystems.", "layers", "#f97316", 8),
    ("cn", "Computer Networks", "OSI/TCP-IP, routing, HTTP/TLS, DNS, congestion control, and sockets.", "globe", "#14b8a6", 9),
    ("infosec", "Information Security", "Cryptography, authentication, OWASP vulnerabilities, XSS/SQLi, and zero trust.", "shield", "#ef4444", 10),
    ("web", "Web Development", "HTML5, CSS Grid/Flexbox, DOM, REST APIs, state management, and performance.", "layout", "#6366f1", 11),
    ("se", "Software Engineering", "Agile, SDLC, design patterns, testing, CI/CD, and version control.", "wrench", "#84cc16", 12),
    ("math", "Mathematics and Logical Reasoning", "Discrete math, combinatorics, probability, recurrence relations, and logic.", "sigma", "#fb7185", 13),
]

# Tuple format: (category_slug, text, [opt0, opt1, opt2, opt3], correct_idx, hint, explanation, difficulty)
QUESTIONS: list[tuple[str, str, list[str], int, str, str, str]] = [
    # --- 1. Data Structures and Algorithms (Preserved 10 + 4 Expert/Hard) ---
    ("dsa", "What is the time complexity of inserting at the beginning of a linked list?",
     ["O(1)", "O(n)", "O(log n)", "O(n log n)"], 0,
     "The simplest one — only pointer reassignment.",
     "Updating the head pointer and new node's next pointer takes constant O(1) time regardless of list length.", "easy"),
    ("dsa", "Which data structure uses FIFO (First-In, First-Out)?",
     ["Stack", "Queue", "Tree", "Graph"], 1,
     "Think of a line at a bank.",
     "A Queue inserts at the rear (enqueue) and removes from the front (dequeue), preserving FIFO order.", "easy"),
    ("dsa", "Which of these follows LIFO (Last-In, First-Out)?",
     ["Queue", "Array", "Linked List", "Stack"], 3,
     "Last element placed on top goes out first.",
     "A Stack pushes and pops elements from the top, making the most recently added item the first removed.", "easy"),
    ("dsa", "Which binary search tree is strictly height balanced via rotations?",
     ["Binary Tree", "AVL Tree", "Heap", "B-Tree"], 1,
     "Named after Adelson-Velsky and Landis; it performs rotations.",
     "An AVL tree maintains a balance factor of -1, 0, or +1 at every node using LL, RR, LR, and RL rotations.", "medium"),
    ("dsa", "What is the worst-case time complexity of binary search on a sorted array?",
     ["O(n)", "O(log n)", "O(n log n)", "O(1)"], 1,
     "Divide and conquer halves the search space each step.",
     "Binary search halves the remaining interval on every comparison, yielding O(log n) worst-case time.", "easy"),
    ("dsa", "Which data structure uses a hash function to map keys to buckets?",
     ["Stack", "Queue", "Hash Table", "Tree"], 2,
     "Used for average O(1) fast lookup.",
     "A Hash Table computes a hash index from a key to provide expected O(1) insertion, deletion, and lookup.", "easy"),
    ("dsa", "What prevents infinite recursion and stack overflow in recursive algorithms?",
     ["Base case", "Loop", "Recursion", "Array"], 0,
     "The terminating condition in recursion.",
     "A well-defined base case stops recursive calls from pushing frames onto the call stack indefinitely.", "easy"),
    ("dsa", "Depth-First Search (DFS) relies on which data structure?",
     ["Queue", "Stack", "Heap", "Array"], 1,
     "Think LIFO or the recursion call stack.",
     "DFS explores as deep as possible before backtracking, using either an explicit Stack or the call stack.", "medium"),
    ("dsa", "Which of these is a non-linear data structure?",
     ["Array", "Queue", "Tree", "Stack"], 2,
     "It branches hierarchically.",
     "Trees organize elements hierarchically with parent-child edges rather than in a single sequential line.", "easy"),
    ("dsa", "Which traversal of a Binary Search Tree yields keys in sorted ascending order?",
     ["Preorder", "Postorder", "Inorder", "Level order"], 2,
     "Left -> Root -> Right.",
     "Inorder traversal visits the left subtree (smaller keys), the root, and then the right subtree (larger keys).", "medium"),
    ("dsa", "What is the worst-case time complexity of QuickSort without randomized pivot or median-of-three?",
     ["O(n log n)", "O(n)", "O(n^2)", "O(log n)"], 2,
     "Consider an already sorted array with the last element chosen as pivot.",
     "Unbalanced partitions of size n-1 and 0 cause QuickSort to degrade to O(n^2) time.", "hard"),
    ("dsa", "Which algorithm finds shortest paths from a single source in a graph with negative edge weights (no negative cycles)?",
     ["Dijkstra's Algorithm", "Bellman-Ford Algorithm", "Prim's Algorithm", "Kruskal's Algorithm"], 1,
     "It relaxes all edges V-1 times.",
     "Bellman-Ford handles negative edge weights by relaxing every edge |V|-1 times and can detect negative cycles.", "hard"),
    ("dsa", "What is the amortized time complexity of union and find using Union-Find with path compression and union by rank?",
     ["O(log n)", "O(alpha(n))", "O(sqrt(n))", "O(n)"], 1,
     "Involves the inverse Ackermann function.",
     "Combining path compression and union by rank achieves O(alpha(n)) amortized time per operation, practically constant.", "expert"),
    ("dsa", "In a Min-Heap of n elements, what is the tight time complexity to build the heap bottom-up from an unsorted array?",
     ["O(n log n)", "O(n)", "O(log n)", "O(n^2)"], 1,
     "Most nodes are near the leaves and sift down very little.",
     "Floyd's bottom-up heapify sums heights across levels as a convergent geometric series, giving O(n) time.", "expert"),

    # --- 2. Artificial Intelligence (Preserved 10 + 3 Hard/Expert) ---
    ("ai", "What does AI stand for?",
     ["Artificial Intelligence", "Automatic Integration", "Advanced Internet", "Analog Input"], 0,
     "Simulating human intelligence in machines.",
     "AI stands for Artificial Intelligence — systems capable of reasoning, learning, perception, and decision-making.", "easy"),
    ("ai", "Which of these is a well-known AI virtual assistant?",
     ["Siri", "Python", "Java", "C++"], 0,
     "Used on Apple devices.",
     "Siri uses speech recognition and natural language understanding to assist users via voice.", "easy"),
    ("ai", "AI computer vision is widely used in which of these areas?",
     ["Face Recognition", "Washing Machine", "Toaster", "Chair"], 0,
     "Think of unlocking mobile phones.",
     "Face recognition extracts facial embeddings using deep convolutional neural networks.", "easy"),
    ("ai", "Which one is a recognized category of AI capability?",
     ["Weak AI", "Small AI", "Tiny AI", "Basic AI"], 0,
     "Also called Narrow AI.",
     "Weak (Narrow) AI excels at specific tasks like translation or chess, unlike hypothetical Artificial General Intelligence.", "easy"),
    ("ai", "Which everyday application relies heavily on AI routing and traffic prediction?",
     ["Google Maps", "Paint", "Notepad", "Calculator"], 0,
     "Used for navigation and ETAs.",
     "Google Maps combines graph search with ML traffic prediction models to estimate travel times and reroute.", "easy"),
    ("ai", "What is Machine Learning?",
     ["Learning patterns from data by machines", "Manual hardcoding of every rule", "3D game rendering", "Static HTML building"], 0,
     "A core subfield of AI.",
     "Machine Learning enables models to improve task performance from experience and data without explicit rules.", "easy"),
    ("ai", "What does an autonomous AI agent do in its environment?",
     ["Perceives and acts autonomously", "Only speaks", "Just renders static images", "Only writes text files"], 0,
     "Sense -> Think -> Act loop.",
     "An intelligent agent perceives its environment through sensors and takes actions via actuators to maximize utility.", "easy"),
    ("ai", "Which of the following is NOT typically a foundational pillar of AI systems?",
     ["Intelligence", "Learning", "Reasoning", "House Painting"], 3,
     "Pick the non-technical physical chore.",
     "AI relies on reasoning, learning, perception, and knowledge representation — not manual house painting.", "easy"),
    ("ai", "AI is making major breakthroughs in which critical domain?",
     ["Healthcare diagnostics", "Couch design", "Wall painting", "None of these"], 0,
     "Used in medical imaging and triage.",
     "AI assists clinicians with radiology screening, drug discovery, and early disease risk prediction.", "easy"),
    ("ai", "Modern AI systems mainly operate using?",
     ["Data and Algorithms", "Pure luck", "Coin tosses", "Random guessing"], 0,
     "Data-driven optimization.",
     "AI combines statistical learning algorithms, optimization, and structured/unstructured datasets.", "easy"),
    ("ai", "Which heuristic property guarantees A* search finds the optimal path in a graph?",
     ["Heuristic is non-negative and admissible", "Heuristic always overestimates cost", "Graph has zero branching", "Heuristic equals depth"], 0,
     "Never overestimate the true remaining cost.",
     "An admissible heuristic h(n) <= h*(n) ensures A* never prunes the true shortest path before expanding the goal.", "hard"),
    ("ai", "In Transformer architectures, what mechanism allows tokens to weigh relationships with all other tokens simultaneously?",
     ["Self-Attention", "Max Pooling", "Batch Normalization", "K-Means Clustering"], 0,
     "Computes Query, Key, and Value dot products.",
     "Scaled dot-product self-attention computes contextual relevance across the entire sequence in parallel.", "hard"),
    ("ai", "In Reinforcement Learning, what does the Bellman Optimality Equation express?",
     ["Optimal value equals immediate reward plus discounted best future value", "Gradient descent step size decay", "Posterior probability via Bayes rule", "SVD decomposition of reward matrix"], 0,
     "Relates V*(s) to max over actions of R + gamma * V*(s').",
     "The Bellman Optimality Equation decomposes sequential decision-making into immediate reward plus discounted optimal continuation.", "expert"),

    # --- 3. Object-Oriented Programming (Preserved 10 + 3 Hard/Expert) ---
    ("oop", "Which of these is NOT one of the four core OOP principles?",
     ["Encapsulation", "Inheritance", "Polymorphism", "Compilation"], 3,
     "Think of a build/translation step rather than OOP design.",
     "The four core OOP pillars are Encapsulation, Abstraction, Inheritance, and Polymorphism; compilation is a build phase.", "easy"),
    ("oop", "Which C++ keyword allocates an object dynamically on the heap?",
     ["class", "new", "this", "object"], 1,
     "Used for dynamic memory allocation.",
     "In C++, `new` allocates heap memory and invokes the object's constructor, returning a pointer.", "easy"),
    ("oop", "Function overloading in a class demonstrates which OOP concept?",
     ["Inheritance", "Polymorphism", "Encapsulation", "Abstraction"], 1,
     "Same function name, different parameter lists.",
     "Function overloading is compile-time (static) polymorphism resolved by parameter types and counts.", "easy"),
    ("oop", "Which construct best defines a pure behavioral contract for abstraction in OOP?",
     ["Concrete Class", "Object", "Interface / Abstract Class", "Constructor"], 2,
     "Contains pure virtual methods / method signatures.",
     "Interfaces and abstract classes expose essential behavior signatures while hiding concrete implementation details.", "medium"),
    ("oop", "Hiding internal object fields behind private access modifiers and getters/setters illustrates?",
     ["Abstraction", "Encapsulation", "Polymorphism", "Inheritance"], 1,
     "Data hiding and bundling.",
     "Encapsulation bundles data and methods together while restricting direct external mutation of internal state.", "easy"),
    ("oop", "In inheritance, a base class is also commonly referred to as a?",
     ["Derived class", "Sub class", "Parent / Super class", "Leaf class"], 2,
     "Opposite of child class.",
     "The class being inherited from is called the base, parent, or super class.", "easy"),
    ("oop", "Which constructor takes zero parameters?",
     ["Default constructor", "Parameterized constructor", "Copy constructor", "Move constructor"], 0,
     "Generated automatically if no constructors are defined.",
     "A default constructor requires no arguments and initializes an object to a baseline state.", "easy"),
    ("oop", "Which special member function releases resources when an object's lifetime ends?",
     ["Destructor", "Constructor", "Operator", "Wrapper"], 0,
     "Invoked automatically on deletion or scope exit.",
     "A destructor (~ClassName) cleans up memory, file handles, and locks when an object goes out of scope.", "easy"),
    ("oop", "Runtime (dynamic) polymorphism in C++ relies on?",
     ["Function overloading", "Templates", "Virtual functions", "Macros"], 2,
     "Dispatched via the vtable at runtime.",
     "Virtual functions allow a base pointer/reference to invoke the most derived override dynamically through the vtable.", "medium"),
    ("oop", "A primary software engineering benefit of OOP inheritance and composition is code?",
     ["Duplication", "Reuse", "Complication", "Deletion"], 1,
     "Aligns with the DRY principle.",
     "Modular classes and shared abstractions encourage reuse and maintainability without duplicating logic.", "easy"),
    ("oop", "What does the Liskov Substitution Principle (LSP) require?",
     ["Subtypes must be substitutable for their base types without breaking correctness", "Classes must only have one method", "All attributes must be public", "Multiple inheritance must be avoided"], 0,
     "The 'L' in SOLID.",
     "LSP states that derived classes must honor the behavioral contracts and invariants promised by the base class.", "hard"),
    ("oop", "Why should a base class with virtual functions in C++ declare a virtual destructor?",
     ["To ensure derived destructors run when deleting through a base pointer", "To speed up arithmetic", "To prevent stack allocation", "To make constructors virtual"], 0,
     "Avoids partial destruction and memory leaks.",
     "Without a virtual destructor, `delete basePtr` invokes only the base destructor, causing undefined behavior and leaks.", "hard"),
    ("oop", "How does the Diamond Problem arise in multiple inheritance, and how does C++ resolve it?",
     ["Ambiguous shared base subobject; resolved with virtual inheritance", "Cyclic destructor calls; resolved with inline", "Private constructor collision; resolved with friend", "Template bloat; resolved with constexpr"], 0,
     "Use the `virtual` keyword on base class inheritance.",
     "Virtual inheritance ensures only one shared instance of the common ancestor subobject exists in the most derived class.", "expert"),

    # --- 4. Programming Fundamentals ---
    ("pf", "What happens if a recursive function lacks a reachable base case?",
     ["Infinite recursion leading to stack overflow", "Automatic loop conversion", "Zero return value", "Syntax error at compile time"], 0,
     "Call stack frames keep piling up.",
     "Every recursive call allocates a stack frame; without termination, the call stack exhausts memory.", "easy"),
    ("pf", "Which control structure guarantees its body executes at least once before checking the condition?",
     ["for loop", "while loop", "do-while loop", "switch statement"], 2,
     "Post-test loop.",
     "A do-while loop evaluates its continuation condition at the bottom of the loop body.", "easy"),
    ("pf", "What is the key difference between passing an argument by value vs by reference?",
     ["Pass-by-value copies data; pass-by-reference aliases the original variable", "Pass-by-value is always faster", "Pass-by-reference cannot modify integers", "They behave identically"], 0,
     "Think of modifying the caller's variable.",
     "Pass-by-value creates an independent copy, whereas pass-by-reference lets the callee read and mutate the caller's storage.", "medium"),
    ("pf", "What is an off-by-one error commonly caused by?",
     ["Confusing 0-based indexing or `<` vs `<=` loop bounds", "Using floating point numbers", "Declaring constants", "Writing comments"], 0,
     "Classic fencepost bug.",
     "Off-by-one errors happen when loops iterate one time too many or too few due to boundary conditions.", "easy"),
    ("pf", "What does short-circuit evaluation mean in `if (A && B)`?",
     ["If A is false, B is not evaluated", "Both A and B always execute", "B runs before A", "The compiler skips the if block"], 0,
     "Essential for null-pointer guards like `ptr && ptr->val`.",
     "With logical AND (`&&`), if the left operand is false, the overall result is guaranteed false so the right side is skipped.", "medium"),
    ("pf", "Why should floating-point numbers generally not be compared with exact `==`?",
     ["Binary representation introduces tiny rounding/precision errors", "CPUs cannot compare floats", "`==` only works on strings", "Floats are always integers"], 0,
     "Think of `0.1 + 0.2 != 0.3` in IEEE 754.",
     "IEEE 754 binary floats cannot represent many decimal fractions exactly; compare `abs(a - b) < epsilon` instead.", "hard"),
    ("pf", "What is tail recursion?",
     ["A recursive call is the very last operation before returning", "A loop inside main()", "Recursion with two base cases", "Calling a function from a destructor"], 0,
     "Allows compilers to reuse the current stack frame.",
     "Tail-recursive functions perform no pending work after the recursive call, enabling tail-call optimization into O(1) stack.", "hard"),
    ("pf", "In IEEE 754 32-bit float, how many bits are allocated to sign, exponent, and mantissa?",
     ["1 sign, 8 exponent, 23 mantissa", "1 sign, 11 exponent, 52 mantissa", "2 sign, 8 exponent, 22 mantissa", "1 sign, 15 exponent, 16 mantissa"], 0,
     "Total is 32 bits; 64-bit double uses 1, 11, 52.",
     "Single-precision IEEE 754 uses 1 sign bit, 8 biased exponent bits, and 23 explicit fraction bits.", "expert"),

    # --- 5. C++ Programming ---
    ("cpp", "Which C++ smart pointer enforces exclusive ownership of a dynamically allocated object?",
     ["std::shared_ptr", "std::unique_ptr", "std::weak_ptr", "raw pointer"], 1,
     "Cannot be copied, only moved.",
     "`std::unique_ptr` guarantees single ownership and automatically deletes the resource when destroyed.", "medium"),
    ("cpp", "What does RAII stand for in modern C++?",
     ["Resource Acquisition Is Initialization", "Random Access In Iteration", "Runtime Allocation Interface Index", "Recursive Array Inline Initialization"], 0,
     "Tie resource lifetime to object scope.",
     "RAII acquires resources in constructors and releases them in destructors, guaranteeing exception-safe cleanup.", "medium"),
    ("cpp", "Which STL container stores key-value pairs in sorted key order using a Red-Black Tree?",
     ["std::unordered_map", "std::map", "std::vector", "std::deque"], 1,
     "Provides O(log n) lookup and ordered iteration.",
     "`std::map` is an ordered associative container typically backed by a balanced Red-Black Tree.", "medium"),
    ("cpp", "What happens when `std::vector` exceeds its current capacity during `push_back`?",
     ["It allocates a larger contiguous buffer, moves/copies elements, and invalidates iterators", "It crashes immediately", "It switches to a linked list", "It overwrites element 0"], 0,
     "Amortized O(1) growth via geometric reallocation.",
     "Growing beyond capacity triggers reallocation (typically 1.5x or 2x), invalidating existing pointers and iterators.", "hard"),
    ("cpp", "What is the purpose of `std::move` in C++11 and later?",
     ["Casts an lvalue to an rvalue reference to enable move semantics", "Copies memory byte-by-byte", "Deletes a pointer safely", "Sorts a container in place"], 0,
     "It doesn't actually move anything by itself — it's a cast.",
     "`std::move` converts an expression into an rvalue reference (`T&&`), allowing move constructors/assignment to steal resources.", "hard"),
    ("cpp", "What does `constexpr` guarantee when applied to a function or variable?",
     ["It can be evaluated at compile time", "It runs only on the GPU", "It disables optimization", "It is thread-local"], 0,
     "Constant expressions computed during compilation.",
     "`constexpr` enables compile-time evaluation when given constant arguments, reducing runtime overhead.", "medium"),
    ("cpp", "Which STL container guarantees O(1) push_front, push_back, and random access via segmented blocks?",
     ["std::list", "std::deque", "std::set", "std::forward_list"], 1,
     "Double-ended queue.",
     "`std::deque` uses a map of fixed-size chunks, offering O(1) insertion at both ends and O(1) indexed access.", "hard"),
    ("cpp", "Why does `std::weak_ptr` exist alongside `std::shared_ptr`?",
     ["To break reference cycles without incrementing the strong reference count", "To speed up integer math", "To replace std::string", "To allocate stack memory"], 0,
     "Prevents memory leaks in cyclic graphs.",
     "`std::weak_ptr` observes a `shared_ptr`-managed object without owning it, breaking circular ownership leaks.", "expert"),

    # --- 6. Python ---
    ("python", "Which built-in Python data type is immutable?",
     ["list", "dict", "set", "tuple"], 3,
     "Uses parentheses `(1, 2, 3)`.",
     "Tuples cannot be modified in place after creation, making them hashable when containing hashable elements.", "easy"),
    ("python", "What keyword turns a Python function into a lazy generator?",
     ["return", "yield", "async", "lambda"], 1,
     "Produces items one at a time on iteration.",
     "`yield` suspends function state and returns a value to the caller, resuming from that point on the next `next()` call.", "easy"),
    ("python", "What is the average time complexity of `x in my_set` in Python?",
     ["O(n)", "O(log n)", "O(1)", "O(n^2)"], 2,
     "Python sets are backed by hash tables.",
     "Python `set` and `dict` use open-addressing hash tables, giving O(1) average membership testing.", "medium"),
    ("python", "What does a Python `@decorator` fundamentally do?",
     ["Wraps a function/class to extend or modify its behavior", "Compiles Python to C", "Deletes unused variables", "Creates a new thread automatically"], 0,
     "Higher-order function syntactic sugar.",
     "`@dec` above `def f()` is syntactic sugar for `f = dec(f)`, enabling reusable cross-cutting wrappers.", "medium"),
    ("python", "What is the Global Interpreter Lock (GIL) in CPython?",
     ["A mutex allowing only one thread to execute Python bytecode at a time", "A syntax checker", "A database transaction lock", "A garbage collector algorithm"], 0,
     "Affects CPU-bound multi-threading in CPython.",
     "The GIL serializes bytecode execution per process; `multiprocessing` or C extensions are used for CPU-bound parallelism.", "hard"),
    ("python", "What is the subtle trap of using a mutable default argument like `def f(x=[])`?",
     ["The same list object is shared across all calls that omit `x`", "Python raises a SyntaxError", "The list becomes immutable", "Memory is leaked every second"], 0,
     "Default arguments are evaluated once at function definition time.",
     "Always default to `None` and initialize `x = []` inside the function body to avoid shared state bugs.", "medium"),
    ("python", "Which dunder methods implement the Context Manager protocol (`with` statement)?",
     ["__init__ and __del__", "__enter__ and __exit__", "__iter__ and __next__", "__get__ and __set__"], 1,
     "Guarantees cleanup even if an exception occurs.",
     "`__enter__` runs on entering the `with` block and `__exit__` always runs on exit to release resources.", "hard"),
    ("python", "What is the MRO (Method Resolution Order) algorithm used by modern Python classes?",
     ["C3 Linearization", "Depth-First Left-to-Right", "Breadth-First Search", "Dijkstra's Algorithm"], 0,
     "Preserves monotonicity in multiple inheritance.",
     "Python uses C3 Linearization (`Class.__mro__`) to compute a consistent, monotonic inheritance lookup order.", "expert"),

    # --- 7. Database Management Systems ---
    ("dbms", "Which SQL clause filters groups created by `GROUP BY`?",
     ["WHERE", "HAVING", "ORDER BY", "DISTINCT"], 1,
     "`WHERE` filters rows before grouping; this filters after.",
     "`HAVING` applies aggregate conditions (e.g., `HAVING COUNT(*) > 5`) after `GROUP BY` forms groups.", "easy"),
    ("dbms", "What do the four letters in ACID transactions stand for?",
     ["Atomicity, Consistency, Isolation, Durability", "Availability, Concurrency, Indexing, Distribution", "Access, Control, Integrity, Data", "Atomic, Cached, Indexed, Distributed"], 0,
     "Core guarantees of reliable RDBMS transactions.",
     "ACID ensures all-or-nothing execution (Atomicity), valid state transitions (Consistency), safe concurrency (Isolation), and persistence (Durability).", "easy"),
    ("dbms", "A relation is in Third Normal Form (3NF) if it is in 2NF and has no?",
     ["Primary keys", "Transitive dependencies of non-key attributes on candidate keys", "Foreign keys", "Null values"], 1,
     "Non-key columns should depend only on the key, the whole key, and nothing but the key.",
     "3NF eliminates transitive dependencies where a non-prime attribute determines another non-prime attribute.", "medium"),
    ("dbms", "Which data structure do most relational databases use for standard B-Tree / range indexes?",
     ["B+ Tree", "Stack", "Singly Linked List", "Adjacency Matrix"], 0,
     "Stores all record pointers in linked leaf nodes.",
     "B+ Trees keep internal nodes compact for high fan-out and link leaf nodes sequentially for fast range scans.", "medium"),
    ("dbms", "What concurrency anomaly occurs when Transaction A reads rows matching a condition, Transaction B inserts a new matching row and commits, and Transaction A re-reads seeing the new row?",
     ["Dirty Read", "Phantom Read", "Lost Update", "Deadlock"], 1,
     "A new 'ghost' row appears inside a range query.",
     "Phantom reads occur when newly inserted rows satisfy a repeated range predicate under lower isolation levels.", "hard"),
    ("dbms", "Why are covering indexes faster for certain SQL queries?",
     ["All requested columns exist in the index itself, avoiding table heap lookups", "They disable logging", "They compress strings to 1 bit", "They bypass SQL parsing"], 0,
     "Enables Index-Only Scans.",
     "When the index contains every column in SELECT and WHERE, the engine answers the query directly from the index.", "hard"),
    ("dbms", "In Write-Ahead Logging (WAL), what rule guarantees crash recovery durability?",
     ["Log records must be flushed to durable storage before dirty data pages are written", "Data pages are written before logs", "Indexes are rebuilt on every commit", "Locks are released before commit"], 0,
     "Log first, modify data pages later.",
     "WAL ensures recovery can redo committed transactions and undo uncommitted ones after a crash.", "expert"),
    ("dbms", "What does the CAP theorem state for distributed data stores during a network partition?",
     ["A system must choose between Consistency and Availability", "A system can guarantee Consistency, Availability, and Partition tolerance simultaneously", "Databases must use SQL", "Latency is always zero"], 0,
     "In the presence of P, pick C or A.",
     "When a partition occurs, nodes cannot both serve every request (A) and guarantee linearizable reads (C).", "hard"),

    # --- 8. Operating Systems ---
    ("os", "What is the key difference between a process and a thread?",
     ["Processes have isolated address spaces; threads share their process address space", "Threads cannot run on multiple cores", "Processes share heap memory by default", "Threads are slower to create than processes"], 0,
     "Lightweight execution units inside a process.",
     "Threads within the same process share code, heap, and file descriptors, while each maintains its own stack and registers.", "easy"),
    ("os", "Which CPU scheduling algorithm minimizes average waiting time for a known set of jobs (non-preemptive)?",
     ["First-Come First-Served", "Shortest Job First (SJF)", "Round Robin", "Random"], 1,
     "Execute the shortest burst first.",
     "SJF provably yields minimal average waiting time when job burst lengths are known in advance.", "medium"),
    ("os", "Which four Coffman conditions must ALL hold simultaneously for a deadlock to occur?",
     ["Mutual Exclusion, Hold and Wait, No Preemption, Circular Wait", "Paging, Swapping, Thrashing, Caching", "Fork, Exec, Wait, Exit", "Starvation, Livelock, Race, Mutex"], 0,
     "Breaking any one prevents deadlock.",
     "Deadlock requires Mutual Exclusion, Hold & Wait, No Preemption, and Circular Wait simultaneously.", "medium"),
    ("os", "What is 'thrashing' in virtual memory systems?",
     ["System spends more time swapping pages to/from disk than executing instructions", "CPU clock frequency doubles", "A hard drive physically spins faster", "Cache hit rate reaches 100%"], 0,
     "Working set exceeds available physical RAM frames.",
     "When active processes lack enough frames for their working sets, constant page faults collapse CPU utilization.", "hard"),
    ("os", "What hardware component accelerates virtual-to-physical address translation?",
     ["TLB (Translation Lookaside Buffer)", "ALU", "BIOS", "DMA Controller"], 0,
     "A specialized associative cache inside the MMU.",
     "The TLB caches recent page-table entries so virtual address translation avoids extra memory lookups on hits.", "medium"),
    ("os", "What is Priority Inversion and how do real-time OS kernels mitigate it?",
     ["Low-priority task holds a lock needed by high-priority task; mitigated via Priority Inheritance", "Threads run backwards; mitigated via Round Robin", "Stack grows upwards; mitigated via paging", "Disk blocks fragment; mitigated via defrag"], 0,
     "Remember the Mars Pathfinder bug.",
     "Priority Inheritance temporarily boosts the lock-holding low-priority thread's priority so it releases the mutex quickly.", "expert"),
    ("os", "Which mechanism transitions a CPU from User Mode to Kernel Mode safely?",
     ["System Call / Software Interrupt (Trap)", "Pointer dereference", "Function inlining", "Loop unrolling"], 0,
     "Controlled gate into OS privileges.",
     "A trap/syscall instruction switches privilege rings through a vetted kernel interrupt vector table.", "medium"),
    ("os", "How does Copy-on-Write (CoW) optimize `fork()` in POSIX operating systems?",
     ["Parent and child share read-only memory pages until one writes, copying only modified pages", "It copies the entire RAM immediately", "It pauses the parent until child exits", "It stores child memory on disk"], 0,
     "Lazy page duplication.",
     "CoW marks shared pages read-only and triggers a page fault to copy only pages actually mutated after `fork()`.", "hard"),

    # --- 9. Computer Networks ---
    ("cn", "Which layer of the OSI model is responsible for logical IP addressing and packet routing?",
     ["Data Link Layer (2)", "Network Layer (3)", "Transport Layer (4)", "Application Layer (7)"], 1,
     "Routers operate here.",
     "Layer 3 (Network) handles IP addressing and end-to-end routing across interconnected networks.", "easy"),
    ("cn", "What is the 3-way handshake sequence used to establish a TCP connection?",
     ["SYN -> SYN-ACK -> ACK", "ACK -> SYN -> FIN", "GET -> POST -> OK", "HELLO -> PING -> PONG"], 0,
     "Synchronize and acknowledge sequence numbers.",
     "Client sends SYN, server replies SYN-ACK, and client confirms with ACK before data transfer begins.", "easy"),
    ("cn", "Which protocol translates human-readable domain names into IP addresses?",
     ["DHCP", "DNS", "ARP", "ICMP"], 1,
     "Internet's phonebook.",
     "DNS (Domain Name System) resolves domain names like example.com into IPv4/IPv6 addresses.", "easy"),
    ("cn", "How does TCP differ fundamentally from UDP?",
     ["TCP is connection-oriented and reliable; UDP is connectionless with minimal overhead", "UDP guarantees packet order", "TCP has no congestion control", "UDP uses a 3-way handshake"], 0,
     "Reliability vs low-latency datagrams.",
     "TCP guarantees ordered, lossless delivery with flow/congestion control; UDP sends lightweight datagrams without delivery guarantees.", "medium"),
    ("cn", "Which protocol resolves a known IPv4 address to a local MAC hardware address on a LAN?",
     ["DNS", "ARP", "BGP", "TLS"], 1,
     "Address Resolution Protocol.",
     "ARP broadcasts on the local subnet asking which MAC address owns a given IPv4 address.", "medium"),
    ("cn", "What problem does TCP Congestion Control (e.g., AIMD / Slow Start) solve?",
     ["Prevents senders from overwhelming intermediate network routers and links", "Encrypts HTTP payloads", "Assigns MAC addresses", "Compresses HTML files"], 0,
     "Adjusts cwnd based on ACKs and packet loss.",
     "Slow Start and Congestion Avoidance dynamically probe network capacity via the congestion window (`cwnd`).", "hard"),
    ("cn", "In HTTPS, what is the role of the TLS handshake before HTTP data flows?",
     ["Authenticates server identity via certificates and negotiates symmetric session keys", "Compresses CSS files", "Replaces IP addresses with ports", "Disables TCP"], 0,
     "Uses asymmetric crypto to establish fast symmetric encryption.",
     "TLS verifies X.509 certificates and performs Diffie-Hellman/ECDHE key exchange to derive shared symmetric keys.", "hard"),
    ("cn", "Why does BGP (Border Gateway Protocol) use path-vector routing instead of link-state flooding across the entire Internet?",
     ["Autonomous Systems need policy-based loop-free routing at global Internet scale", "BGP cannot compute hops", "Routers lack memory for IPv4", "DNS replaces BGP"], 0,
     "Inter-domain routing between ISPs.",
     "BGP exchanges AS_PATH attributes so independent networks enforce routing policies and avoid loops without sharing internal topologies.", "expert"),

    # --- 10. Information Security ---
    ("infosec", "Why should user passwords NEVER be stored in plaintext or encrypted with a shared reversible key?",
     ["A database leak would expose every user's password; salted slow hashes prevent recovery", "Plaintext uses too much disk space", "Hashes can be decrypted instantly", "Browsers reject hashed passwords"], 0,
     "Use salted PBKDF2, bcrypt, or Argon2.",
     "One-way salted slow key-derivation functions make precomputed rainbow tables and brute-force attacks infeasible.", "easy"),
    ("infosec", "What vulnerability allows attackers to inject malicious SQL commands through unsanitized user input?",
     ["Cross-Site Scripting (XSS)", "SQL Injection (SQLi)", "CSRF", "Clickjacking"], 1,
     "Prevented by parameterized queries / prepared statements.",
     "SQL Injection occurs when user input is concatenated directly into SQL queries instead of bound as parameters.", "easy"),
    ("infosec", "What is the primary defense against Cross-Site Scripting (XSS)?",
     ["Context-aware output encoding/escaping and Content Security Policy (CSP)", "Using HTTP instead of HTTPS", "Storing passwords in localStorage", "Disabling CORS completely"], 0,
     "Never render untrusted HTML/JS verbatim.",
     "Properly escaping untrusted data in HTML/DOM contexts (`textContent` over `innerHTML`) blocks injected scripts.", "medium"),
    ("infosec", "How do `HttpOnly` and `SameSite` cookie flags protect session tokens?",
     ["`HttpOnly` blocks JS access (XSS theft); `SameSite` mitigates cross-origin CSRF", "They compress cookies", "They store cookies permanently forever", "They encrypt passwords on the client"], 0,
     "Defense in depth for web sessions.",
     "`HttpOnly` prevents `document.cookie` from reading session tokens, while `SameSite` restricts cross-site cookie transmission.", "medium"),
    ("infosec", "In asymmetric (public-key) cryptography, how is a digital signature created and verified?",
     ["Signed with sender's private key; verified with sender's public key", "Signed with public key; verified with private key", "Signed with MD5 only", "Encrypted with receiver's private key"], 0,
     "Only the private key holder can produce the signature.",
     "Signing hashes the message and signs with the author's private key; anyone with the public key can verify authenticity.", "hard"),
    ("infosec", "What is Cross-Site Request Forgery (CSRF)?",
     ["Tricking an authenticated user's browser into sending an unintended state-changing request", "Cracking Wi-Fi WPA2 passwords", "Overloading a server with UDP packets", "Reading /etc/passwd via path traversal"], 0,
     "Exploits automatic browser cookie attachment.",
     "CSRF abuses ambient credentials (cookies) from another origin; mitigated with CSRF tokens and `SameSite` cookies.", "hard"),
    ("infosec", "Why is constant-time comparison (`hmac.compare_digest`) important when verifying tokens or MACs?",
     ["It prevents timing side-channel attacks that leak prefix matches byte-by-byte", "It runs 100x faster than `==`", "It compresses the token", "It automatically hashes the string"], 0,
     "Standard `==` short-circuits on the first mismatched byte.",
     "Measuring microsecond timing differences lets attackers deduce secret bytes one by one unless comparison takes constant time.", "expert"),

    # --- 11. Web Development ---
    ("web", "Which CSS layout system excels at two-dimensional (rows AND columns simultaneously) layouts?",
     ["Flexbox", "CSS Grid", "Float", "Inline-block"], 1,
     "1D = Flexbox; 2D = Grid.",
     "CSS Grid manages both row and column tracks simultaneously, making complex responsive dashboards clean.", "easy"),
    ("web", "Which HTTP status code indicates a resource was successfully created on the server?",
     ["200 OK", "201 Created", "204 No Content", "404 Not Found"], 1,
     "Returned by POST endpoints creating new entities.",
     "201 Created confirms the request succeeded and created one or more new resources.", "easy"),
    ("web", "Why is `POST` or `DELETE` preferred over `GET` for state-changing operations?",
     ["`GET` is supposed to be safe and idempotent; caches/links shouldn't trigger mutations", "`GET` cannot carry URL parameters", "`POST` is encrypted automatically without HTTPS", "`GET` only returns XML"], 0,
     "HTTP semantics and safety.",
     "Safe methods like GET/HEAD must not mutate server state because browsers, prefetchers, and crawlers invoke them freely.", "medium"),
    ("web", "What does CORS (Cross-Origin Resource Sharing) control?",
     ["Which origins browsers permit to read responses from a different origin", "Server CPU throttling", "Database foreign keys", "CSS font loading speed"], 0,
     "Browser same-origin policy relaxation headers.",
     "CORS headers like `Access-Control-Allow-Origin` tell the browser whether cross-origin JS may inspect the HTTP response.", "medium"),
    ("web", "How does Event Delegation improve DOM performance in JavaScript?",
     ["Attaching one listener to a parent container instead of hundreds of child listeners", "Running JS on the server", "Removing all CSS animations", "Disabling bubbling"], 0,
     "Relies on event bubbling and `event.target.closest()`.",
     "Event delegation uses event bubbling to handle dynamic child elements with O(1) listener memory overhead.", "medium"),
    ("web", "What is the difference between `debounce` and `throttle` for high-frequency UI events?",
     ["Debounce waits until events pause; throttle executes at most once per fixed interval", "Throttle waits forever; debounce runs every frame", "They are identical", "Debounce only works for clicks"], 0,
     "Search input = debounce; scroll tracking = throttle.",
     "Debouncing delays execution until quiet time elapses; throttling caps execution rate to regular intervals.", "hard"),
    ("web", "In the browser rendering pipeline, which CSS properties can be animated on the compositor thread without triggering Layout or Paint?",
     ["`transform` and `opacity`", "`width` and `height`", "`top` and `left`", "`margin` and `padding`"], 0,
     "GPU-composited properties for smooth 60fps UI.",
     "Animating `transform` and `opacity` skips expensive layout reflow and repaint stages, running smoothly on the compositor.", "expert"),

    # --- 12. Software Engineering ---
    ("se", "In Git, what is the key difference between `git merge` and `git rebase`?",
     ["Merge preserves branching history with a merge commit; rebase replays commits onto a new base linearly", "Rebase deletes remote branches", "Merge rewrites commit hashes", "They do the exact same thing"], 0,
     "Non-destructive history vs linear commit graph.",
     "Merge joins histories via a two-parent commit; rebase replays commits cleanly on top of the target branch.", "medium"),
    ("se", "What does the Dependency Inversion Principle (DIP) advocate?",
     ["High-level modules should depend on abstractions, not concrete low-level implementations", "Always inherit from concrete classes", "Store dependencies in global variables", "Write zero interfaces"], 0,
     "The 'D' in SOLID.",
     "Both high-level policy and low-level detail should depend on shared interfaces, decoupling modules for testing and flexibility.", "medium"),
    ("se", "What characterizes the Testing Pyramid?",
     ["Many fast unit tests at the base, fewer integration tests, and minimal slow end-to-end tests", "Only manual QA testing", "100% end-to-end UI tests and zero unit tests", "Testing only in production"], 0,
     "Fast feedback loops and maintainability.",
     "Unit tests are cheap and pinpoint failures quickly; E2E tests validate critical journeys without becoming brittle.", "easy"),
    ("se", "Which GoF design pattern provides a single shared point of access or decouples event publishers from subscribers?",
     ["Observer Pattern (for pub/sub)", "Builder Pattern", "Adapter Pattern", "Flyweight Pattern"], 0,
     "One-to-many dependency notification.",
     "The Observer pattern notifies registered subscribers automatically whenever the subject's state changes.", "medium"),
    ("se", "What is Continuous Integration (CI)?",
     ["Automatically building and running tests on every code commit/PR to catch defects early", "Deploying directly without tests", "Manual quarterly code merges", "Writing documentation once a year"], 0,
     "Automated merge-time verification.",
     "CI validates every integration automatically with builds, linters, and test suites before bugs accumulate.", "easy"),
    ("se", "What is Cyclomatic Complexity a measure of?",
     ["The number of linearly independent execution paths through a function", "Number of lines of comments", "Total RAM allocated", "Database table count"], 0,
     "Higher values mean more branches and test cases needed.",
     "McCabe's cyclomatic complexity counts decision points (`if`, `while`, `case`) to quantify code path complexity.", "hard"),
    ("se", "In Domain-Driven Design / Clean Architecture, what is an Idempotent API operation?",
     ["Repeating the exact same request multiple times produces the same server state as calling it once", "It always returns 500 on retry", "It deletes the database", "It requires no authentication"], 0,
     "Safe to retry on network timeouts.",
     "Idempotency ensures duplicate retries (e.g. via idempotency keys) do not double-charge or create duplicate side effects.", "expert"),

    # --- 13. Mathematics and Logical Reasoning ---
    ("math", "How many ways can 5 distinct books be arranged on a shelf?",
     ["25", "60", "120", "720"], 2,
     "Compute 5! = 5 x 4 x 3 x 2 x 1.",
     "The number of permutations of n distinct items is n!, and 5! = 120.", "easy"),
    ("math", "What is the logical negation of 'All algorithms in this suite are O(n)'?",
     ["No algorithms are O(n)", "At least one algorithm in this suite is NOT O(n)", "All algorithms are O(n^2)", "Half of the algorithms are O(1)"], 1,
     "Negating universal quantifier `forall x P(x)` gives `exists x ~P(x)`.",
     "To disprove a universal claim ('all'), you only need a single counterexample ('at least one is not').", "medium"),
    ("math", "Solve the recurrence T(n) = 2T(n/2) + n using the Master Theorem:",
     ["Theta(n)", "Theta(n log n)", "Theta(n^2)", "Theta(log n)"], 1,
     "Same complexity as MergeSort.",
     "Here a=2, b=2, so n^(log_b a) = n^1 = f(n). By Master Theorem Case 2, T(n) = Theta(n log n).", "medium"),
    ("math", "If you flip a fair coin 3 times, what is the probability of getting at least one Head?",
     ["3/8", "1/2", "7/8", "1/8"], 2,
     "Compute 1 - P(all Tails).",
     "P(all 3 Tails) = (1/2)^3 = 1/8, so P(at least one Head) = 1 - 1/8 = 7/8.", "easy"),
    ("math", "What is the sum of degrees of all vertices in any undirected graph with E edges (Handshaking Lemma)?",
     ["E", "2E", "E^2", "V + E"], 1,
     "Each edge contributes to two endpoints.",
     "Every edge adds 1 to the degree of each of its two endpoint vertices, so the total sum equals 2E.", "medium"),
    ("math", "In modular arithmetic, what is (7 * 9) mod 11?",
     ["6", "8", "10", "5"], 1,
     "63 = 5 * 11 + remainder.",
     "63 divided by 11 gives quotient 5 (55) with remainder 8.", "easy"),
    ("math", "By the Pigeonhole Principle, at least how many items must you pick from 4 distinct colors to guarantee 3 of the same color?",
     ["7", "8", "9", "12"], 2,
     "Worst case before guarantee: 2 of each color + 1.",
     "With 4 colors, you can pick at most 2 * 4 = 8 without getting 3 of one color; the 9th guarantees a triplet.", "hard"),
    ("math", "According to Bayes' Theorem, if a test has 99% sensitivity, 95% specificity, and disease prevalence is 1%, why is P(Disease | Positive) much lower than 99%?",
     ["False positives from the 99% healthy population outnumber true positives", "Sensitivity is irrelevant", "Tests are always 50/50", "Specificity is negative"], 0,
     "Base-rate fallacy!",
     "Out of 10,000 people: ~99 true positives vs ~495 false positives (5% of 9,900), so posterior probability is ~16.7%.", "expert"),
]

ACHIEVEMENTS: list[tuple[str, str, str, str, str, int, str, int]] = [
    ("first_victory", "First Victory", "Complete your very first quiz on NexusQuiz.", "award", "#10b981", 75, "quizzes_completed", 1),
    ("perfect_score", "Perfect Score", "Answer 100% of questions correctly in a quiz.", "sparkles", "#fbbf24", 150, "perfect_score", 1),
    ("speed_demon", "Speed Demon", "Score 80%+ while using less than 45% of the timer.", "zap", "#38bdf8", 140, "speed_demon", 1),
    ("consistency_3", "Hat Trick Streak", "Maintain a 3-day learning streak.", "flame", "#f97316", 120, "streak_days", 3),
    ("consistency_7", "Unstoppable Week", "Maintain a 7-day learning streak.", "flame", "#ef4444", 300, "streak_days", 7),
    ("knowledge_explorer", "Knowledge Explorer", "Complete quizzes in 4 different categories.", "compass", "#a855f7", 180, "categories_played", 4),
    ("polymath_8", "Tech Polymath", "Complete quizzes in 8 different categories.", "globe", "#06b6d4", 350, "categories_played", 8),
    ("rising_star", "Rising Star", "Reach Level 3 (Explorer).", "star", "#eab308", 150, "level_reached", 3),
    ("scholar_tier", "Dedicated Scholar", "Reach Level 5 (Scholar).", "book-open", "#6366f1", 300, "level_reached", 5),
    ("quiz_master_100", "Quiz Master", "Complete 100 quizzes across any modes.", "crown", "#f43f5e", 1000, "quizzes_completed", 100),
    ("daily_challenger", "Daily Contender", "Complete a Daily Challenge quiz.", "calendar", "#14b8a6", 125, "daily_challenge", 1),
    ("ranked_victor", "Ranked Victor", "Score 80%+ in Competitive Ranked Mode.", "shield", "#818cf8", 200, "ranked_master", 1),
    ("diamond_tier", "Diamond Mind", "Achieve a Competitive Rating of 1850+ (Diamond).", "gem", "#38bdf8", 500, "rating_reached", 1850),
]

DEMO_USERS: list[dict[str, Any]] = [
    {"username": "admin", "email": "admin@nexusquiz.dev", "pw": "Admin@123", "role": "admin", "display": "Nexus Admin", "avatar": "avatar-crown", "xp": 9400, "rating": 2240, "quizzes": 48, "answered": 480, "correct": 442, "streak": 12},
    {"username": "fakhar", "email": "fakhar@nexusquiz.dev", "pw": "Quiz@123", "role": "user", "display": "Fakhar Abbas", "avatar": "avatar-1", "xp": 6600, "rating": 1920, "quizzes": 36, "answered": 360, "correct": 324, "streak": 9},
    {"username": "aisha_ai", "email": "aisha@nexusquiz.dev", "pw": "Quiz@123", "role": "user", "display": "Aisha Noor", "avatar": "avatar-2", "xp": 7400, "rating": 2080, "quizzes": 41, "answered": 410, "correct": 376, "streak": 7},
    {"username": "zain_algo", "email": "zain@nexusquiz.dev", "pw": "Quiz@123", "role": "user", "display": "Zain Tariq", "avatar": "avatar-3", "xp": 4800, "rating": 1680, "quizzes": 29, "answered": 290, "correct": 249, "streak": 5},
    {"username": "sara_sec", "email": "sara@nexusquiz.dev", "pw": "Quiz@123", "role": "user", "display": "Sara Malik", "avatar": "avatar-4", "xp": 3100, "rating": 1480, "quizzes": 22, "answered": 220, "correct": 182, "streak": 4},
    {"username": "omar_cpp", "email": "omar@nexusquiz.dev", "pw": "Quiz@123", "role": "user", "display": "Omar Farooq", "avatar": "avatar-5", "xp": 1950, "rating": 1340, "quizzes": 15, "answered": 150, "correct": 121, "streak": 3},
]


def seed_database(db: Database) -> None:
    """Idempotently populate categories, questions, achievements, demo users, and daily challenge."""
    with db.transaction() as conn:
        # 1. Categories
        slug_to_id: dict[str, int] = {}
        for slug, name, desc, icon, color, order in CATEGORIES:
            conn.execute(
                """
                INSERT OR IGNORE INTO categories (slug, name, description, icon, color, sort_order)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (slug, name, desc, icon, color, order),
            )
            row = conn.execute("SELECT id FROM categories WHERE slug = ?", (slug,)).fetchone()
            slug_to_id[slug] = int(row["id"])

        # 2. Questions (only seed if table is empty so admin edits persist)
        q_count = conn.execute("SELECT COUNT(*) AS c FROM questions").fetchone()["c"]
        if q_count == 0:
            for slug, text, opts, correct_idx, hint, expl, diff in QUESTIONS:
                conn.execute(
                    """
                    INSERT INTO questions (category_id, question_text, options_json, correct_index, hint, explanation, difficulty, source)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'curated')
                    """,
                    (slug_to_id[slug], text, json.dumps(opts), correct_idx, hint, expl, diff),
                )

        # 3. Achievements
        for code, name, desc, icon, color, xp_rew, ctype, ctarget in ACHIEVEMENTS:
            conn.execute(
                """
                INSERT OR IGNORE INTO achievements (code, name, description, icon, badge_color, xp_reward, criteria_type, criteria_target)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (code, name, desc, icon, color, xp_rew, ctype, ctarget),
            )

        # 4. Demo users (if no users yet)
        u_count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if u_count == 0:
            today = date.today()
            user_ids: dict[str, int] = {}
            all_ach = conn.execute("SELECT id, criteria_type, criteria_target FROM achievements").fetchall()
            for du in DEMO_USERS:
                pw_hash = hash_password(du["pw"])
                cur = conn.execute(
                    "INSERT INTO users (username, email, password_hash, role, is_guest) VALUES (?, ?, ?, ?, 0)",
                    (du["username"], du["email"], pw_hash, du["role"]),
                )
                uid = int(cur.lastrowid)
                user_ids[du["username"]] = uid
                lvl = compute_level(du["xp"])
                rnk = compute_rank(du["rating"])
                acc = round((du["correct"] / du["answered"]) * 100, 1)

                conn.execute(
                    "INSERT INTO user_profiles (user_id, display_name, avatar, bio) VALUES (?, ?, ?, ?)",
                    (uid, du["display"], du["avatar"], f"{lvl['title']} competing in {rnk['rank']} division."),
                )
                conn.execute(
                    """
                    INSERT INTO user_statistics (
                        user_id, total_quizzes, total_questions_answered, total_correct,
                        best_score, best_accuracy, avg_time_sec, total_time_sec,
                        current_streak, longest_streak, last_activity_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        uid, du["quizzes"], du["answered"], du["correct"],
                        10, 100.0, 46.5, int(du["quizzes"] * 46.5),
                        du["streak"], du["streak"] + 2, today.isoformat(),
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO user_ratings (
                        user_id, xp, level, level_title, rating, peak_rating, competitive_rank, ranked_played, ranked_wins
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (uid, du["xp"], lvl["level"], lvl["title"], du["rating"], du["rating"] + 45, rnk["rank"], 12, 9),
                )
                conn.execute(
                    "INSERT INTO leaderboards (user_id, scope, rating, xp, accuracy, quizzes_played) VALUES (?, 'global', ?, ?, ?, ?)",
                    (uid, du["rating"], du["xp"], acc, du["quizzes"]),
                )
                for ach in all_ach:
                    unlocked = 1 if (ach["criteria_type"] == "quizzes_completed" and du["quizzes"] >= ach["criteria_target"]) or (ach["criteria_type"] == "level_reached" and lvl["level"] >= ach["criteria_target"]) else 0
                    conn.execute(
                        "INSERT INTO user_achievements (user_id, achievement_id, progress, unlocked, unlocked_at) VALUES (?, ?, ?, ?, CASE WHEN ? = 1 THEN datetime('now') ELSE NULL END)",
                        (uid, ach["id"], ach["criteria_target"] if unlocked else 0, unlocked, unlocked),
                    )
                # Seed recent completed sessions for weekly/monthly charts & leaderboards
                for day_offset in range(0, 6):
                    s_date = (today - timedelta(days=day_offset)).strftime("%Y-%m-%d 14:30:00")
                    cat_id = slug_to_id[CATEGORIES[day_offset % len(CATEGORIES)][0]]
                    conn.execute(
                        """
                        INSERT INTO quiz_sessions (
                            user_id, mode, category_id, difficulty, total_questions, time_limit_sec,
                            question_plan_json, lifelines_json, status, score, correct_count, accuracy,
                            xp_earned, rating_before, rating_after, rating_delta, time_taken_sec, started_at, completed_at
                        ) VALUES (?, 'ranked', ?, 'hard', 10, 100, '[]', '{}', 'completed', 9, 9, 90.0, 210, ?, ?, 18, 44, ?, ?)
                        """,
                        (uid, cat_id, du["rating"] - 18, du["rating"], s_date, s_date),
                    )

            # Seed sample friendships for SocialGraph demonstration
            pairs = [
                ("fakhar", "aisha_ai"),
                ("fakhar", "zain_algo"),
                ("aisha_ai", "sara_sec"),
                ("zain_algo", "omar_cpp"),
                ("sara_sec", "admin"),
            ]
            for u1, u2 in pairs:
                conn.execute(
                    "INSERT OR IGNORE INTO friends (user_id, friend_id, status) VALUES (?, ?, 'accepted')",
                    (user_ids[u1], user_ids[u2]),
                )
                conn.execute(
                    "INSERT OR IGNORE INTO friends (user_id, friend_id, status) VALUES (?, ?, 'accepted')",
                    (user_ids[u2], user_ids[u1]),
                )

        # 5. Ensure Today's Daily Challenge exists
        ensure_daily_challenge(conn)


def ensure_daily_challenge(conn: Any) -> dict[str, Any]:
    today_str = date.today().isoformat()
    existing = conn.execute("SELECT * FROM daily_challenges WHERE challenge_date = ?", (today_str,)).fetchone()
    if existing:
        return dict(existing)

    cats = conn.execute("SELECT id, name FROM categories WHERE is_active = 1 ORDER BY id").fetchall()
    day_idx = date.today().toordinal() % len(cats)
    chosen_cat = cats[day_idx]
    q_rows = conn.execute(
        "SELECT id FROM questions WHERE category_id = ? AND is_active = 1 ORDER BY id LIMIT 8",
        (chosen_cat["id"],),
    ).fetchall()
    if len(q_rows) < 5:
        q_rows = conn.execute("SELECT id FROM questions WHERE is_active = 1 ORDER BY RANDOM() LIMIT 8").fetchall()
    q_ids = [int(r["id"]) for r in q_rows]
    title = f"Daily Gauntlet: {chosen_cat['name']}"
    desc = f"Conquer today's curated {chosen_cat['name']} challenge for +150 Bonus XP!"
    conn.execute(
        """
        INSERT INTO daily_challenges (challenge_date, category_id, title, description, difficulty, question_ids_json, bonus_xp)
        VALUES (?, ?, ?, ?, 'mixed', ?, 150)
        """,
        (today_str, chosen_cat["id"], title, desc, json.dumps(q_ids)),
    )
    return {
        "challenge_date": today_str,
        "category_id": chosen_cat["id"],
        "title": title,
        "description": desc,
        "difficulty": "mixed",
        "question_ids_json": json.dumps(q_ids),
        "bonus_xp": 150,
    }
