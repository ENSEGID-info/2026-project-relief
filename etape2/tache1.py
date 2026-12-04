#Martin BERTHET#

def oogoog(n):
    if n==2:
        return 2
    else:
        return n*oogoog(n-1)