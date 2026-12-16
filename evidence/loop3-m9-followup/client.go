// Direct TLS 1.3 follow-up. Fixed lab alias, fresh connections and no session cache.
package main
import ("crypto/tls"; "encoding/binary"; "encoding/json"; "net"; "os"; "runtime"; "time")
type recorder struct{net.Conn; buf []byte}
func (r *recorder) Write(b []byte)(int,error){r.buf=append(r.buf,b...);return r.Conn.Write(b)}
func take(b *[]byte,n int)[]byte{v:=(*b)[:n];*b=(*b)[n:];return v}
func u16(b *[]byte)int{return int(binary.BigEndian.Uint16(take(b,2)))}
func vec(b *[]byte)[]byte{n:=u16(b);return take(b,n)}
func hello(raw []byte)(gs,ks []int){
 if len(raw)<6 || raw[0]!=22 || raw[5]!=1{return}
 b:=raw[5+4+2+32:];take(&b,1+int(b[0]));vec(&b);take(&b,1+int(b[0]))
 e:=vec(&b)
 for len(e)>0 {id:=u16(&e);v:=vec(&e);if id==10{g:=vec(&v);for len(g)>0{gs=append(gs,u16(&g))}}
 if id==51{k:=vec(&v);for len(k)>0{ks=append(ks,u16(&k));vec(&k)}}}
 return
}
func run(port,mode string)map[string]any{
 out:=map[string]any{"go":runtime.Version(),"port":port,"offer":mode}
 curves:=[]tls.CurveID{tls.X25519MLKEM768,tls.X25519}
 if mode=="alone"{curves=curves[:1]}
 raw,err:=net.DialTimeout("tcp","target:"+port,4*time.Second)
 if err!=nil{out["error"]=err.Error();return out}
 defer raw.Close();raw.SetDeadline(time.Now().Add(8*time.Second))
 r:=&recorder{Conn:raw}
 c:=tls.Client(r,&tls.Config{ServerName:"target",InsecureSkipVerify:true,MinVersion:tls.VersionTLS13,MaxVersion:tls.VersionTLS13,CurvePreferences:curves})
 err=c.Handshake()
 out["groups"],out["shares"]=hello(r.buf)
 if err!=nil{out["error"]=err.Error();return out}
 st:=c.ConnectionState();out["completed"]=st.HandshakeComplete;out["selected"]=int(st.CurveID);out["resumed"]=st.DidResume
 return out
}
func main(){
 for _,port:=range os.Args[1:]{
 for _,m:=range []string{"mixed","alone","alone","mixed"}{json.NewEncoder(os.Stdout).Encode(run(port,m))}
 }
}
