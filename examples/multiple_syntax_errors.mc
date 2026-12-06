int main() {
    int n = 2;
    int divisor = 2;
    int isPrime = 1

    while (n <= 50) {
        divisor = 2;
        isPrime = 1;

        while (divisor * divisor <= n) {
            if (n % divisor == 0) {
                isPrime = 0;
            }

            divisor = divisor + 1
        }

        if (isPrime == 1) {
            print(n);
        }

        n = n + 1;
    }

    return 0;
}
