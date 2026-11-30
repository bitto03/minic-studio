// Demonstrate functions, variables, arithmetic, branching and loops.
int square(int x) {
    return x * x;
}
int main() {
    int i = 1;
    int total = 0;
    while (i <= 4) {
        total = total + square(i);
        i = i + 1;
    }
    if (total == 30) {
        print(total);
    } else {
        print(0);
    }
    return 0;
}
