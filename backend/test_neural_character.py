import unittest,struct,json,tempfile,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
from engine import ff
from neural_character import glb_validate,generate_mesh
def sample(doc):
    data=json.dumps(doc).encode();data+=b' '*((-len(data))%4)
    return struct.pack('<4sII',b'glTF',2,20+len(data))+struct.pack('<I4s',len(data),b'JSON')+data
class NeuralTest(unittest.TestCase):
    def test_mesh_api_protocol(self):
        glb=sample({'asset':{'version':'2.0'},'meshes':[{'primitives':[]}]})
        self.assertEqual(glb_validate(glb)['meshes'],1)
        with self.assertRaises(ValueError):glb_validate(sample({'meshes':[{}],'buffers':[{'uri':'https://example.com/x'}]}))
        received=[]
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                received.append((self.path,json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
                self.send_response(200);self.end_headers();self.wfile.write(glb)
            def log_message(self,*a):pass
        server=HTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);src=root/'image.png';out=root/'mesh.glb'
                ff(['-f','lavfi','-i','color=red:s=32x32','-frames:v','1','-threads','1',str(src)])
                result=generate_mesh(src,out,False,server.server_port)
                self.assertEqual(result['meshes'],1);self.assertEqual(out.read_bytes(),glb)
                self.assertEqual(received[0][0],'/generate');self.assertEqual(received[0][1]['type'],'glb')
        finally:server.shutdown();server.server_close();thread.join()
if __name__=='__main__':unittest.main()
