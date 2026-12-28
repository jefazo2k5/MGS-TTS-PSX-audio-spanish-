"""Intérprete reducido independiente para ensayar el bytecode de las pistas de Mantis."""
from historia.gcl import Body,g,need
from radio_pal import number
from itertools import product

def probar(raw):
    b=Body(raw)
    def expr(k):
        _,_,a,z,_=b.by[k]
        st=[]
        def valor(v):return reg[v] if isinstance(v,str) else v
        while a<z:
            t,x,y=g.token(raw,a,z)
            if t==160:break
            if t>>4==1:st.append(raw[a:y].hex())
            elif t in (0xa2,0xb0,0xb4,0xb6):
                der=valor(st.pop());izq=st.pop()
                if t==0xb6:
                    need(izq in reg,'Escritura fuera de prueba')
                    reg[izq]=der;st.append(der)
                else:
                    v=valor(izq)
                    st.append(int({0xa2:not der,0xb0:v>=der,0xb4:v or der}[t]))
            else:st.append(number(raw,(a,t,x,y,())))
            a=y
        need(len(st)==1,'Prueba de expresión incompleta')
        return valor(st[0])
    def ejecutar(i):
        for u in b.kids[i]:
            op=b.by[u][1]>>4
            if b.bytes(u)==b'\0':break
            if op==3:expr(u)
            elif op==7:eventos.append(b.bytes(u)[1:4][::-1].hex())
            else:
                need(b.ident(u)==g.IF_COMMAND,'Orden ajena a la prueba')
                a,c,*otros=b.kids[u]
                if expr(a):ejecutar(c)
                elif len(otros)>1:ejecutar(b.kids[otros[0]][0])
    for n,guardado,puerto,estatua in product(range(9),range(9),range(2),range(2)):
        reg={'110005b8':n,'110005c2':guardado,'1406001d':puerto,'1401002a':estatua}
        eventos=[]
        ejecutar(0)
        if not puerto or guardado>=n:
            need(eventos==['11ffc5'] and reg['1406001d']==1 and reg['110005c2']==(guardado if puerto else n)
                 and reg['1401002a']==estatua,'Consejo del puerto incorrecto')
        else:
            need(eventos==([] if estatua else ['37cbba','0167d5'])+['b5366d'] and reg['1401002a']==1 and
                 reg['110005c2']==guardado and reg['1406001d']==puerto,'Consejo de las estatuas incorrecto')
    return 324
