int main() { volatile int i = 2; int *p = new int[1]; p[i] = 1; delete[] p; }
