import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';
import 'dart:ui';
import '../services/api_service.dart';
import '../widgets/student_app_bar.dart';

class AlumniConnectScreen extends StatefulWidget {
  const AlumniConnectScreen({super.key});

  @override
  State<AlumniConnectScreen> createState() => _AlumniConnectScreenState();
}

class _AlumniConnectScreenState extends State<AlumniConnectScreen> {
  List<dynamic> _posts = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _fetchPosts();
  }

  Future<void> _fetchPosts() async {
    try {
      final posts = await ApiService.getAlumniPosts();
      setState(() {
        _posts = posts;
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Error loading alumni posts: $e')),
      );
      setState(() => _isLoading = false);
    }
  }

  String _formatDate(String isoDate) {
    try {
      final date = DateTime.parse(isoDate).toLocal();
      return DateFormat('MMM d, yyyy • h:mm a').format(date);
    } catch (e) {
      return isoDate;
    }
  }

  void _showAddPostDialog() {
    final TextEditingController contentController = TextEditingController();

    showDialog(
      context: context,
      builder: (context) {
        return AlertDialog(
          title: Text('New Post', style: GoogleFonts.poppins(fontWeight: FontWeight.bold)),
          content: TextField(
            controller: contentController,
            maxLines: 4,
            decoration: const InputDecoration(
              hintText: 'Share your advice or ask a question...',
              border: OutlineInputBorder(),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: Text('Cancel', style: GoogleFonts.poppins()),
            ),
            ElevatedButton(
              onPressed: () async {
                final content = contentController.text.trim();
                if (content.isNotEmpty) {
                  Navigator.pop(context); // Pop here is fine.
                  setState(() => _isLoading = true);
                  try {
                    await ApiService.createAlumniPost(content);
                    _fetchPosts();
                  } catch (e) {
                    if (!mounted) return;
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(content: Text('Failed to post: $e')),
                    );
                    setState(() => _isLoading = false);
                  }
                }
              },
              style: ElevatedButton.styleFrom(backgroundColor: Colors.indigo),
              child: Text('Post', style: GoogleFonts.poppins(color: Colors.white)),
            ),
          ],
        );
      },
    );
  }

  void _showAddReplyDialog(int postId) {
    final TextEditingController contentController = TextEditingController();

    showDialog(
      context: context,
      builder: (context) {
        return AlertDialog(
          title: Text('Reply', style: GoogleFonts.poppins(fontWeight: FontWeight.bold)),
          content: TextField(
            controller: contentController,
            maxLines: 3,
            decoration: const InputDecoration(
              hintText: 'Write your reply...',
              border: OutlineInputBorder(),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: Text('Cancel', style: GoogleFonts.poppins()),
            ),
            ElevatedButton(
              onPressed: () async {
                final content = contentController.text.trim();
                if (content.isNotEmpty) {
                  Navigator.pop(context);
                  setState(() => _isLoading = true);
                  try {
                    await ApiService.createAlumniReply(postId, content);
                    _fetchPosts();
                  } catch (e) {
                    if (!mounted) return;
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(content: Text('Failed to reply: $e')),
                    );
                    setState(() => _isLoading = false);
                  }
                }
              },
              style: ElevatedButton.styleFrom(backgroundColor: Colors.indigo),
              child: Text('Reply', style: GoogleFonts.poppins(color: Colors.white)),
            ),
          ],
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      appBar: const StudentAppBar(title: 'Alumni Connect', showBackButton: false),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _fetchPosts,
              child: _posts.isEmpty
                  ? Center(child: Text('No posts yet! Be the first to post.', style: GoogleFonts.poppins()))
                  : ListView.builder(
                      padding: const EdgeInsets.all(16),
                      itemCount: _posts.length,
                      itemBuilder: (context, index) {
                        final post = _posts[index];
                        final replies = post['replies'] as List<dynamic>? ?? [];

                        return Container(
                          margin: const EdgeInsets.only(bottom: 16),
                          decoration: BoxDecoration(
                            boxShadow: [
                              BoxShadow(
                                color: Colors.black.withOpacity(0.05),
                                blurRadius: 10,
                                spreadRadius: 2,
                              )
                            ]
                          ),
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(20),
                            child: BackdropFilter(
                              filter: ImageFilter.blur(sigmaX: 10, sigmaY: 10),
                              child: Container(
                                padding: const EdgeInsets.all(16),
                                decoration: BoxDecoration(
                                  color: Colors.white.withOpacity(0.6),
                                  borderRadius: BorderRadius.circular(20),
                                  border: Border.all(color: Colors.white.withOpacity(0.8), width: 1.5),
                                ),
                                child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    CircleAvatar(
                                      backgroundColor: Colors.indigo[100],
                                      backgroundImage: post['author_profile_image'] != null
                                          ? NetworkImage(post['author_profile_image'])
                                          : null,
                                      child: post['author_profile_image'] == null
                                          ? Text(
                                              (post['author_name'] ?? 'U').toString().substring(0, 1).toUpperCase(),
                                              style: GoogleFonts.poppins(color: Colors.indigo, fontWeight: FontWeight.bold),
                                            )
                                          : null,
                                    ),
                                    const SizedBox(width: 12),
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          Text(
                                            post['author_name'] ?? 'Unknown',
                                            style: GoogleFonts.poppins(fontWeight: FontWeight.bold, fontSize: 16),
                                          ),
                                          Text(
                                            _formatDate(post['created_at'] ?? ''),
                                            style: GoogleFonts.poppins(color: Colors.grey[600], fontSize: 12),
                                          ),
                                        ],
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 12),
                                Text(
                                  post['content'] ?? '',
                                  style: GoogleFonts.poppins(fontSize: 15),
                                ),
                                const SizedBox(height: 12),
                                const Divider(),
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                  children: [
                                    Text(
                                      '${replies.length} Replies',
                                      style: GoogleFonts.poppins(color: Colors.grey[700], fontWeight: FontWeight.w500),
                                    ),
                                    TextButton.icon(
                                      onPressed: () => _showAddReplyDialog(post['id']),
                                      icon: const Icon(Icons.reply, size: 18),
                                      label: Text('Reply', style: GoogleFonts.poppins()),
                                    ),
                                  ],
                                ),
                                if (replies.isNotEmpty) ...[
                                  const SizedBox(height: 8),
                                  Container(
                                    padding: const EdgeInsets.all(12),
                                    decoration: BoxDecoration(
                                      color: Colors.grey[100],
                                      borderRadius: BorderRadius.circular(8),
                                    ),
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: replies.map((reply) {
                                        return Padding(
                                          padding: const EdgeInsets.only(bottom: 8.0),
                                          child: Column(
                                            crossAxisAlignment: CrossAxisAlignment.start,
                                            children: [
                                              Row(
                                                children: [
                                                  CircleAvatar(
                                                    radius: 12,
                                                    backgroundColor: Colors.indigo[50],
                                                    backgroundImage: reply['author_profile_image'] != null
                                                        ? NetworkImage(reply['author_profile_image'])
                                                        : null,
                                                    child: reply['author_profile_image'] == null
                                                        ? Text(
                                                            (reply['author_name'] ?? 'U').toString().substring(0, 1).toUpperCase(),
                                                            style: GoogleFonts.poppins(fontSize: 10, color: Colors.indigo, fontWeight: FontWeight.bold),
                                                          )
                                                        : null,
                                                  ),
                                                  const SizedBox(width: 6),
                                                  Text(
                                                    reply['author_name'] ?? 'Unknown',
                                                    style: GoogleFonts.poppins(fontWeight: FontWeight.bold, fontSize: 13),
                                                  ),
                                                  const SizedBox(width: 8),
                                                  Text(
                                                    _formatDate(reply['created_at'] ?? ''),
                                                    style: GoogleFonts.poppins(color: Colors.grey[500], fontSize: 11),
                                                  ),
                                                ],
                                              ),
                                              const SizedBox(height: 2),
                                              Text(
                                                reply['content'] ?? '',
                                                style: GoogleFonts.poppins(fontSize: 13),
                                              ),
                                              const Divider(),
                                            ],
                                          ),
                                        );
                                      }).toList(),
                                    ),
                                  ),
                                ],
                              ],
                            ),
                          ),
                        ),
                      ),
                    );
                  },
                    ),
            ),
      floatingActionButton: FloatingActionButton(
        onPressed: _showAddPostDialog,
        backgroundColor: Colors.indigo,
        child: const Icon(Icons.add, color: Colors.white),
      ),
    );
  }
}
