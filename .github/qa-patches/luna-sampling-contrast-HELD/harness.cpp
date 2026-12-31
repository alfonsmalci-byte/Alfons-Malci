#include "luna_gguf.hpp"
#include "ggml-backend.h"
#include <filesystem>
#include <iostream>
#include <fstream>
#include <sstream>
int main(int argc,char **argv){
 if(argc!=3)return 2;
 std::ifstream input(argv[2],std::ios::binary);
 if(!input) return 3;
 std::ostringstream bytes;bytes<<input.rdbuf();
 std::atomic_bool cancelled{false};
 try{
  const auto lib=std::filesystem::path(argv[0]).parent_path() / "llama-b13368";
  ggml_backend_load_all_from_path(lib.c_str());
  std::cout << luna_generate(argv[1],bytes.str(),2,cancelled) << "\n";
  return 0;
 }catch(const std::exception &e){std::cerr<<"HELD "<<e.what()<<"\n";return 4;}
}
