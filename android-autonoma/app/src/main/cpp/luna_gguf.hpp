#pragma once

#include <atomic>
#include <string>

constexpr int LUNA_CONTEXT_TOKENS = 1024;
constexpr int LUNA_OUTPUT_TOKENS = 160;
std::string luna_generate(const std::string & path, const std::string & user_text,
                          int threads, std::atomic_bool & cancelled, bool trace = false);

#ifdef __ANDROID__
std::string luna_qa_generate_descriptor(int fd, long long offset, long long length,
                                      const std::string & user_text, int threads, std::atomic_bool & cancelled, bool trace);
#else
std::string luna_qa_generate_embedded(const std::string & path, long long offset,
                                    const std::string & user_text, int threads, std::atomic_bool & cancelled);
#endif
