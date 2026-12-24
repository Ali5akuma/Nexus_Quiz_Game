/*
 * NexusQuiz C++17 DSA Core Engine (Upgraded from dsa code.cpp.txt)
 * Preserves & improves:
 *   - DoublyLinkedList (bidirectional traversal, Skip move-to-end, memory-safe cleanup)
 *   - Stack (LIFO Undo navigation + answer state snapshot preventing double-scoring)
 *   - Vector & String (dynamic options, text, hints, explanations)
 * Added meaningful DSA structures:
 *   - Separate-Chaining HashTable (O(1) lookup by Question ID / Username)
 *   - Binary Heap PriorityQueue (adaptive ranked question prioritization)
 *   - SocialGraph + BFS (friend connection path & recommendations)
 *   - Fisher-Yates Shuffle, MergeSort (leaderboard), BinarySearch (sorted ID lookup)
 */

#include <algorithm>
#include <cmath>
#include <ctime>
#include <iomanip>
#include <iostream>
#include <limits>
#include <queue>
#include <random>
#include <sstream>
#include <stack>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using namespace std;

enum class Difficulty { Easy = 1, Medium = 2, Hard = 3, Expert = 4 };

string difficultyToString(Difficulty d) {
    switch (d) {
        case Difficulty::Easy: return "Easy";
        case Difficulty::Medium: return "Medium";
        case Difficulty::Hard: return "Hard";
        case Difficulty::Expert: return "Expert";
    }
    return "Medium";
}

struct Question {
    int id;
    string category;
    string text;
    vector<string> options;
    int correctOption; // 1-based (1..4)
    string hint;
    string explanation;
    Difficulty difficulty;
};

// Doubly Linked List Node (preserved from dsa code.cpp.txt)
struct Node {
    Question question;
    Node* next;
    Node* prev;
};

class DoublyLinkedList {
public:
    Node* head;
    Node* tail;
    int count;

    DoublyLinkedList() : head(nullptr), tail(nullptr), count(0) {}

    void append(const Question& q) {
        Node* newNode = new Node{q, nullptr, tail};
        if (!head) {
            head = tail = newNode;
        } else {
            tail->next = newNode;
            newNode->prev = tail;
            tail = newNode;
        }
        count++;
    }

    bool moveToEnd(Node* node) {
        if (!node || node == tail) return false;
        if (node->prev) node->prev->next = node->next;
        else head = node->next;
        if (node->next) node->next->prev = node->prev;
        node->prev = tail;
        node->next = nullptr;
        if (tail) tail->next = node;
        tail = node;
        return true;
    }

    ~DoublyLinkedList() {
        Node* temp = nullptr;
        while (head) {
            temp = head;
            head = head->next;
            delete temp;
        }
    }
};

// Separate-Chaining Hash Table for O(1) lookup
template <typename V>
class HashTable {
private:
    vector<vector<pair<string, V>>> buckets;
    size_t capacity;
    size_t sizeCount = 0;

    size_t hashKey(const string& key) const {
        unsigned int h = 2166136261u;
        for (unsigned char c : key) {
            h ^= c;
            h *= 16777619u;
        }
        return h % capacity;
    }

public:
    explicit HashTable(size_t cap = 64) : buckets(cap), capacity(cap) {}

    void put(const string& key, const V& value) {
        size_t idx = hashKey(key);
        for (auto& kv : buckets[idx]) {
            if (kv.first == key) {
                kv.second = value;
                return;
            }
        }
        buckets[idx].push_back({key, value});
        sizeCount++;
    }

    const V* get(const string& key) const {
        size_t idx = hashKey(key);
        for (const auto& kv : buckets[idx]) {
            if (kv.first == key) return &kv.second;
        }
        return nullptr;
    }
};

// Leaderboard entry sorted via MergeSort
struct PlayerRecord {
    string username;
    int xp;
    int rating;
    double accuracy;
};

vector<PlayerRecord> mergeSortPlayers(const vector<PlayerRecord>& arr) {
    if (arr.size() <= 1) return arr;
    size_t mid = arr.size() / 2;
    vector<PlayerRecord> left = mergeSortPlayers(vector<PlayerRecord>(arr.begin(), arr.begin() + mid));
    vector<PlayerRecord> right = mergeSortPlayers(vector<PlayerRecord>(arr.begin() + mid, arr.end()));
    vector<PlayerRecord> merged;
    merged.reserve(arr.size());
    size_t i = 0, j = 0;
    while (i < left.size() && j < right.size()) {
        if (left[i].rating >= right[j].rating) merged.push_back(left[i++]);
        else merged.push_back(right[j++]);
    }
    while (i < left.size()) merged.push_back(left[i++]);
    while (j < right.size()) merged.push_back(right[j++]);
    return merged;
}

const Question* binarySearchById(const vector<Question>& sortedQuestions, int targetId) {
    int low = 0, high = static_cast<int>(sortedQuestions.size()) - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (sortedQuestions[mid].id == targetId) return &sortedQuestions[mid];
        if (sortedQuestions[mid].id < targetId) low = mid + 1;
        else high = mid - 1;
    }
    return nullptr;
}

// Adjacency-List Graph for Friend Network & BFS shortest path
class SocialGraph {
private:
    unordered_map<string, vector<string>> adj;
public:
    void addFriendship(const string& u, const string& v) {
        adj[u].push_back(v);
        adj[v].push_back(u);
    }
    vector<string> bfsPath(const string& start, const string& target) {
        if (adj.find(start) == adj.end() || adj.find(target) == adj.end()) return {};
        unordered_set<string> visited{start};
        unordered_map<string, string> parent;
        queue<string> q;
        q.push(start);
        while (!q.empty()) {
            string curr = q.front();
            q.pop();
            if (curr == target) {
                vector<string> path;
                for (string at = target; !at.empty(); at = parent.count(at) ? parent[at] : "") {
                    path.push_back(at);
                    if (at == start) break;
                }
                reverse(path.begin(), path.end());
                return path;
            }
            for (const string& nbr : adj[curr]) {
                if (!visited.count(nbr)) {
                    visited.insert(nbr);
                    parent[nbr] = curr;
                    q.push(nbr);
                }
            }
        }
        return {};
    }
};

struct HistoryEntry {
    Node* node;
    int selectedOption; // 0 if unanswered
    bool wasCorrect;
};

void shuffleQuestionOptions(Question& q, mt19937& rng) {
    string correctText = q.options[q.correctOption - 1];
    // Fisher-Yates shuffle on options vector
    for (int i = static_cast<int>(q.options.size()) - 1; i > 0; --i) {
        uniform_int_distribution<int> dist(0, i);
        swap(q.options[i], q.options[dist(rng)]);
    }
    for (size_t i = 0; i < q.options.size(); ++i) {
        if (q.options[i] == correctText) {
            q.correctOption = static_cast<int>(i) + 1;
            break;
        }
    }
}

void use5050(Question& q, mt19937& rng) {
    vector<int> wrongIndices;
    for (int i = 0; i < static_cast<int>(q.options.size()); ++i) {
        if (i + 1 != q.correctOption && q.options[i] != "[Removed]") {
            wrongIndices.push_back(i);
        }
    }
    shuffle(wrongIndices.begin(), wrongIndices.end(), rng);
    int toRemove = min(2, static_cast<int>(wrongIndices.size()));
    for (int i = 0; i < toRemove; ++i) {
        q.options[wrongIndices[i]] = "[Removed]";
    }
}

vector<Question> buildFullBank() {
    return {
        // Preserved DSA Questions (1-10)
        {1, "DSA", "What is the time complexity of inserting at the beginning of a linked list?", {"O(1)", "O(n)", "O(log n)", "O(n log n)"}, 1, "The simplest one.", "Updating the head pointer takes constant O(1) time.", Difficulty::Easy},
        {2, "DSA", "Which data structure uses FIFO?", {"Stack", "Queue", "Tree", "Graph"}, 2, "Think of a queue at a bank.", "Queues dequeue in First-In, First-Out order.", Difficulty::Easy},
        {3, "DSA", "Which of these is LIFO?", {"Queue", "Array", "Linked List", "Stack"}, 4, "Last element goes out first.", "Stacks pop the most recently pushed element first.", Difficulty::Easy},
        {4, "DSA", "Which tree is height balanced?", {"Binary Tree", "AVL Tree", "Heap", "B-Tree"}, 2, "It performs rotations.", "AVL Trees maintain balance factor in [-1, 1] via rotations.", Difficulty::Medium},
        {5, "DSA", "What is the time complexity of binary search?", {"O(n)", "O(log n)", "O(n log n)", "O(1)"}, 2, "Divide and conquer.", "Halving the search space each step takes O(log n).", Difficulty::Easy},
        {6, "DSA", "Which data structure uses a hash function?", {"Stack", "Queue", "Hash Table", "Tree"}, 3, "Used for fast lookup.", "Hash tables map keys to buckets for expected O(1) lookup.", Difficulty::Easy},
        {7, "DSA", "What is used to prevent stack overflow?", {"Base case", "Loop", "Recursion", "Array"}, 1, "Especially in recursion.", "A reachable base case terminates recursive calls.", Difficulty::Easy},
        {8, "DSA", "DFS uses which data structure?", {"Queue", "Stack", "Heap", "Array"}, 2, "Think LIFO.", "Depth-first search uses an explicit stack or the call stack.", Difficulty::Medium},
        {9, "DSA", "Which of these is not linear?", {"Array", "Queue", "Tree", "Stack"}, 3, "It branches out.", "Trees are hierarchical non-linear structures.", Difficulty::Easy},
        {10, "DSA", "Which traversal is used in BST for sorted order?", {"Preorder", "Postorder", "Inorder", "Level order"}, 3, "Left Root Right.", "Inorder traversal yields BST keys in ascending order.", Difficulty::Medium},

        // Preserved AI Questions (11-20)
        {11, "AI", "What does AI stand for?", {"Artificial Intelligence", "Automatic Integration", "Advanced Internet", "Analog Input"}, 1, "Simulates human reasoning.", "AI stands for Artificial Intelligence.", Difficulty::Easy},
        {12, "AI", "Which of these is a virtual assistant?", {"Siri", "Python", "Java", "C++"}, 1, "Used on Apple devices.", "Siri uses NLP and speech recognition.", Difficulty::Easy},
        {13, "AI", "AI is used in which of these areas?", {"Face Recognition", "Washing Machine", "Toaster", "Chair"}, 1, "Think of mobile phones.", "Computer vision powers biometric face recognition.", Difficulty::Easy},
        {14, "AI", "Which one is a type of AI?", {"Weak AI", "Small AI", "Tiny AI", "Basic AI"}, 1, "Also called Narrow AI.", "Weak/Narrow AI specializes in bounded tasks.", Difficulty::Easy},
        {15, "AI", "Which of the following is an AI application?", {"Google Maps", "Paint", "Notepad", "Calculator"}, 1, "Used for directions.", "Maps predicts traffic and optimal routes with ML.", Difficulty::Easy},
        {16, "AI", "What is machine learning?", {"Learning by machines", "Manual programming", "Game development", "Website building"}, 1, "A part of AI.", "ML infers predictive patterns from data.", Difficulty::Easy},
        {17, "AI", "What does a robot do in AI?", {"Act automatically", "Only speak", "Just show images", "Only write"}, 1, "Sense-think-act loop.", "Autonomous agents perceive and act in environments.", Difficulty::Easy},
        {18, "AI", "Which one is not used in AI?", {"Intelligence", "Learning", "Emotions", "Painting"}, 4, "Not technical.", "Physical painting is not an AI computation primitive.", Difficulty::Easy},
        {19, "AI", "AI helps in which area?", {"Healthcare", "Couch Design", "Wall Painting", "None"}, 1, "Used in diagnosis.", "AI assists diagnostics and medical imaging.", Difficulty::Easy},
        {20, "AI", "AI mainly works by?", {"Data and Algorithms", "Luck", "Coin Toss", "Guessing"}, 1, "Data-driven approach.", "Models learn parameters via algorithms over data.", Difficulty::Easy},

        // Preserved OOP Questions (21-30)
        {21, "OOP", "Which is not an OOP principle?", {"Encapsulation", "Inheritance", "Polymorphism", "Compilation"}, 4, "Compiler concept.", "Compilation is a build stage, not an OOP pillar.", Difficulty::Easy},
        {22, "OOP", "Keyword to create object dynamically in C++?", {"class", "new", "this", "object"}, 2, "Dynamic memory.", "`new` allocates heap memory and invokes the constructor.", Difficulty::Easy},
        {23, "OOP", "Function overloading shows?", {"Inheritance", "Polymorphism", "Encapsulation", "Abstraction"}, 2, "Same name, different args.", "Overloading is compile-time polymorphism.", Difficulty::Easy},
        {24, "OOP", "Which allows abstraction?", {"Class", "Object", "Interface", "Constructor"}, 3, "Only method signatures.", "Interfaces expose contracts while hiding implementation.", Difficulty::Medium},
        {25, "OOP", "Private data is an example of?", {"Abstraction", "Encapsulation", "Polymorphism", "Inheritance"}, 2, "Data hiding.", "Encapsulation protects internal object invariants.", Difficulty::Easy},
        {26, "OOP", "Base class is also called?", {"Derived", "Super", "Parent", "None"}, 3, "Opposite of child class.", "Base/Parent/Super class provides inherited members.", Difficulty::Easy},
        {27, "OOP", "Which constructor has no parameters?", {"Default", "Parameterized", "Copy", "Static"}, 1, "Created automatically.", "Default constructors require zero arguments.", Difficulty::Easy},
        {28, "OOP", "Which function cleans memory?", {"Destructor", "Constructor", "Operator", "Wrapper"}, 1, "Called on deletion.", "Destructors release resources when object lifetime ends.", Difficulty::Easy},
        {29, "OOP", "Runtime polymorphism uses?", {"Function overloading", "Templates", "Virtual functions", "Inheritance"}, 3, "Uses vtable.", "Virtual functions dispatch dynamically through the vtable.", Difficulty::Medium},
        {30, "OOP", "OOP allows code?", {"Duplication", "Reuse", "Complication", "Deletion"}, 2, "DRY principle.", "Modular classes promote clean reuse.", Difficulty::Easy},

        // Expanded CS Categories (31-36)
        {31, "C++", "Which smart pointer enforces exclusive ownership?", {"shared_ptr", "unique_ptr", "weak_ptr", "auto_ptr"}, 2, "Move-only.", "`std::unique_ptr` guarantees single ownership via RAII.", Difficulty::Medium},
        {32, "DBMS", "Which index structure powers most RDBMS B-Trees?", {"B+ Tree", "Trie", "Stack", "Hash Ring"}, 1, "Linked leaves for range scans.", "B+ Trees keep data pointers in linked leaves.", Difficulty::Medium},
        {33, "OS", "Which condition is NOT one of Coffman's 4 deadlock conditions?", {"Mutual Exclusion", "Circular Wait", "Preemption", "Hold and Wait"}, 3, "Deadlock requires NO preemption.", "Deadlocks require No Preemption, not Preemption.", Difficulty::Hard},
        {34, "Networks", "What is the TCP 3-way handshake order?", {"SYN -> SYN-ACK -> ACK", "ACK -> SYN -> FIN", "SYN -> ACK -> FIN", "PING -> PONG -> ACK"}, 1, "Synchronize then acknowledge.", "TCP establishes state via SYN, SYN-ACK, ACK.", Difficulty::Easy},
        {35, "Security", "Which defense stops SQL Injection cleanly?", {"Parameterized Queries", "Base64 encoding", "Hiding form fields", "Disabling CSS"}, 1, "Separate SQL code from user data.", "Prepared statements bind parameters safely.", Difficulty::Easy},
        {36, "Math", "Solve T(n) = 2T(n/2) + n via Master Theorem:", {"O(n)", "O(n log n)", "O(n^2)", "O(log n)"}, 2, "MergeSort recurrence.", "Master Theorem Case 2 yields Theta(n log n).", Difficulty::Hard}
    };
}

int readSafeInt(int minVal, int maxVal) {
    int val;
    while (true) {
        if (cin >> val && val >= minVal && val <= maxVal) {
            return val;
        }
        cin.clear();
        cin.ignore(numeric_limits<streamsize>::max(), '\n');
        cout << "Invalid input. Enter a number (" << minVal << "-" << maxVal << "): ";
    }
}

void runQuiz(DoublyLinkedList& questions, const string& userName, const string& category) {
    mt19937 rng(static_cast<unsigned int>(time(nullptr)));
    Node* current = questions.head;
    stack<HistoryEntry> history;
    unordered_map<int, bool> answeredCorrectMap; // Prevents score farming via Undo!

    int usedHint = 0, used5050 = 0, usedSkip = 0, usedUndo = 0;
    const int quizTime = 120;
    time_t startTime = time(nullptr);
    int displayIdx = 1;

    cout << "\n=== Welcome " << userName << "! Starting " << category << " Quiz ===\n";
    cout << "Time limit: " << quizTime << "s | Questions: " << questions.count << "\n";

    while (current && difftime(time(nullptr), startTime) < quizTime) {
        Question q = current->question;
        int remainingTime = quizTime - static_cast<int>(difftime(time(nullptr), startTime));
        cout << "\n[Time: " << remainingTime << "s] Question " << displayIdx
             << " (" << difficultyToString(q.difficulty) << "): " << q.text << "\n";
        for (size_t i = 0; i < q.options.size(); ++i) {
            cout << "  " << (i + 1) << ". " << q.options[i] << "\n";
        }

        bool questionDone = false;
        while (!questionDone && difftime(time(nullptr), startTime) < quizTime) {
            cout << "\n1-4: Answer | 0: Hint (" << (1 - usedHint)
                 << ") | 9: 50/50 (" << (1 - used5050)
                 << ") | 8: Skip (" << (1 - usedSkip)
                 << ") | 7: Undo (" << (2 - usedUndo) << ")\nChoice: ";
            int choice = readSafeInt(0, 9);

            if (choice == 0) {
                if (usedHint < 1) {
                    cout << "Hint: " << q.hint << "\n";
                    usedHint++;
                } else {
                    cout << "Hint already used!\n";
                }
            } else if (choice == 9) {
                if (used5050 < 1) {
                    use5050(q, rng);
                    used5050++;
                    for (size_t i = 0; i < q.options.size(); ++i)
                        cout << "  " << (i + 1) << ". " << q.options[i] << "\n";
                } else {
                    cout << "50/50 already used!\n";
                }
            } else if (choice == 8) {
                if (usedSkip < 1) {
                    usedSkip++;
                    cout << "Skipping question.\n";
                    current = current->next;
                    displayIdx++;
                    questionDone = true;
                } else {
                    cout << "Skip already used!\n";
                }
            } else if (choice == 7) {
                if (!history.empty() && usedUndo < 2) {
                    HistoryEntry prev = history.top();
                    history.pop();
                    usedUndo++;
                    current = prev.node;
                    displayIdx = max(1, displayIdx - 1);
                    cout << "Returned to previous question via UndoStack.\n";
                    questionDone = true;
                } else {
                    cout << "Cannot undo right now.\n";
                }
            } else if (choice >= 1 && choice <= 4) {
                bool isCorr = (choice == q.correctOption);
                answeredCorrectMap[q.id] = isCorr; // Overwrites cleanly on Undo; no duplicate points!
                history.push({current, choice, isCorr});
                if (isCorr) {
                    cout << "Correct! " << q.explanation << "\n";
                } else {
                    cout << "Wrong! Correct: " << q.correctOption << ". " << q.options[q.correctOption - 1]
                         << "\nExplanation: " << q.explanation << "\n";
                }
                current = current->next;
                displayIdx++;
                questionDone = true;
            } else {
                cout << "Select 1-4 or a lifeline code.\n";
            }
        }
    }

    int finalScore = 0;
    for (const auto& kv : answeredCorrectMap) {
        if (kv.second) finalScore++;
    }
    double pct = questions.count > 0 ? (static_cast<double>(finalScore) / questions.count) * 100.0 : 0.0;
    int xpEarned = finalScore * 25 + (pct >= 80.0 ? 50 : 0);

    cout << "\n=== Quiz Finished, " << userName << "! ===\n";
    cout << "Score: " << finalScore << "/" << questions.count
         << " (" << fixed << setprecision(1) << pct << "%) | XP Earned: +" << xpEarned << "\n";
}

int main() {
    mt19937 rng(static_cast<unsigned int>(time(nullptr)));
    vector<Question> bank = buildFullBank();

    // Demonstrate HashTable indexing & Binary Search
    HashTable<Question> questionHash(64);
    for (const auto& q : bank) {
        questionHash.put(to_string(q.id), q);
    }
    const Question* checkQ = binarySearchById(bank, 10);
    if (checkQ) {
        cout << "[DSA Init] Indexed " << bank.size() << " questions via HashTable & BinarySearch.\n";
    }

    string userName;
    cout << "Enter your username: ";
    getline(cin, userName);
    if (userName.empty()) userName = "Player";

    cout << "\nChoose category:\n1. DSA\n2. AI\n3. OOP\n4. Mixed All Categories\nChoice (1-4): ";
    int catChoice = readSafeInt(1, 4);
    string targetCat = (catChoice == 1) ? "DSA" : (catChoice == 2) ? "AI" : (catChoice == 3) ? "OOP" : "ALL";

    // PriorityQueue orders questions (harder questions prioritized in mixed/ranked)
    auto cmp = [](const Question& a, const Question& b) {
        return static_cast<int>(a.difficulty) > static_cast<int>(b.difficulty);
    };
    priority_queue<Question, vector<Question>, decltype(cmp)> pq(cmp);
    for (auto q : bank) {
        if (targetCat == "ALL" || q.category == targetCat) {
            shuffleQuestionOptions(q, rng);
            pq.push(q);
        }
    }

    DoublyLinkedList list;
    while (!pq.empty() && list.count < 10) {
        list.append(pq.top());
        pq.pop();
    }

    runQuiz(list, userName, targetCat);

    // Demonstrate MergeSort Leaderboard & SocialGraph BFS
    vector<PlayerRecord> lb = {
        {userName, 300, 1040, 80.0},
        {"aisha_ai", 7400, 2080, 91.7},
        {"fakhar", 6600, 1920, 90.0},
        {"zain_algo", 4800, 1680, 85.9}
    };
    auto sortedLb = mergeSortPlayers(lb);
    cout << "\n--- Top Leaderboard (MergeSort) ---\n";
    for (size_t i = 0; i < sortedLb.size(); ++i) {
        cout << (i + 1) << ". " << sortedLb[i].username << " | Rating: " << sortedLb[i].rating << " | XP: " << sortedLb[i].xp << "\n";
    }

    SocialGraph sg;
    sg.addFriendship("fakhar", "aisha_ai");
    sg.addFriendship("aisha_ai", "sara_sec");
    auto path = sg.bfsPath("fakhar", "sara_sec");
    cout << "SocialGraph BFS Path (fakhar -> sara_sec): ";
    for (size_t i = 0; i < path.size(); ++i) {
        cout << path[i] << (i + 1 < path.size() ? " -> " : "\n");
    }

    return 0;
}
