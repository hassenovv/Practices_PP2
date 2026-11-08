def generator_vowel(list):
    vowels = 'aeiou'
    for i in list:
        if list[0] in vowels:
            yield i
   
x = generator_vowel("apple")
print(next(x))





