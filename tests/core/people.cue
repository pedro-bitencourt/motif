// A native CUE file: definitions and a constraint on the top-level `age`.
#Person: {name: string, age: int & >=0}
age?: int & <150
